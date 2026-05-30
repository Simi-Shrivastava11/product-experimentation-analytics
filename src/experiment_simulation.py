"""
experiment_simulation.py
------------------------
Core simulation functions for the experiment layer.
Used by: notebooks/02_create_experiment_layer.ipynb
"""

import numpy as np
import pandas as pd

# SIMULATION ASSUMPTIONS  (source of truth — also written to JSON)

SIMULATION_ASSUMPTIONS = {
    "experiment_id":                    "exp_checkout_v2",
    "assignment_date":                  "2011-06-01",
    "analysis_window_days":             90,
    "random_seed":                      42,

    # Ground-truth treatment effects
    "overall_conversion_lift_relative": 0.08,
    "lift_by_device": {
        "Mobile": 0.15,
        "Web":    0.02
    },
    "lift_by_segment": {
        "New":        0.10,
        "Returning":  0.08,
        "High Value": 0.06,
        "At Risk":    0.05
    },
    "lift_by_channel": {
        "Organic":     0.08,
        "Paid Search": 0.08,
        "Paid Social": 0.09,
        "Email":       0.07,
        "Direct":      0.07
    },
    "revenue_per_user_lift_relative":   0.05,
    "aov_lift_relative":                0.0,
    "discount_lift_paid_social":        0.04,

    # Known injected data quality issues
    "injected_issues": {
        "duplicate_assignment_rows": 500,
        "users_in_both_variants":    120,
        "pre_assignment_events":     2000
    }
}

# LOOKUP TABLES

# Base 90-day purchase conversion probability (control group)
SEGMENT_BASE_CONVERSION = {
    "High Value": 0.68,
    "Returning":  0.38,
    "New":        0.22,
    "At Risk":    0.12,
}

# Multipliers applied to the base rate
DEVICE_MODIFIER = {
    "Mobile": 0.92,   # slightly harder to complete checkout on mobile
    "Web":    1.05,
}

CHANNEL_MODIFIER = {
    "Email":       1.15,
    "Direct":      1.10,
    "Organic":     1.00,
    "Paid Search": 0.95,
    "Paid Social": 0.80,
}

# Distribution weights used when assigning device / channel to each user
DEVICE_WEIGHTS = {
    "Mobile": 0.40,
    "Web":    0.60,
}

CHANNEL_WEIGHTS = {
    "Organic":     0.25,
    "Direct":      0.25,
    "Email":       0.20,
    "Paid Search": 0.20,
    "Paid Social": 0.10,
}

# FUNCTION: simulate device and channel

def simulate_device_and_channel(
    users: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Assign a simulated device type and acquisition channel to every user.

    Parameters
    ----------
    users : pre-period user table (one row per user)
    rng   : seeded NumPy random generator

    Returns
    -------
    users DataFrame with two new columns: device, acquisition_channel
    """
    users    = users.copy()
    n        = len(users)
    devices  = list(DEVICE_WEIGHTS.keys())
    d_probs  = list(DEVICE_WEIGHTS.values())
    channels = list(CHANNEL_WEIGHTS.keys())
    c_probs  = list(CHANNEL_WEIGHTS.values())

    users["device"]              = rng.choice(devices,  size=n, p=d_probs)
    users["acquisition_channel"] = rng.choice(channels, size=n, p=c_probs)
    return users

# FUNCTION: simulate experiment assignments

def simulate_experiment_assignments(
    users: pd.DataFrame,
    experiment_id: str,
    assignment_date: str,
    random_seed: int,
    n_duplicates:    int = 500,
    n_both_variants: int = 120,
) -> pd.DataFrame:
    """
    Assign each user to control or treatment at 50/50.
    Injects two types of known data quality issues:
      1. Duplicate assignment rows
      2. Users assigned to both variants

    Returns the RAW assignments DataFrame (issues intact).
    """
    rng = np.random.default_rng(random_seed)
    n   = len(users)

    variants    = rng.choice(["control", "treatment"], size=n, p=[0.5, 0.5])
    assignments = pd.DataFrame({
        "experiment_id":   experiment_id,
        "user_id":         users["user_id"].values,
        "variant":         variants,
        "assignment_date": assignment_date,
    })

    # Issue 1: duplicate rows
    dup_idx    = rng.choice(len(assignments), size=n_duplicates, replace=True)
    duplicates = assignments.iloc[dup_idx].copy()
    assignments = pd.concat([assignments, duplicates], ignore_index=True)

    # Issue 2: users in both variants
    unique_users = assignments.drop_duplicates("user_id")
    both_users   = unique_users.sample(
        n=n_both_variants, random_state=random_seed
    )["user_id"].values

    flip_df = (
        assignments[assignments["user_id"].isin(both_users)]
        .drop_duplicates("user_id")
        .copy()
    )
    flip_df["variant"] = flip_df["variant"].map(
        {"control": "treatment", "treatment": "control"}
    )
    assignments = pd.concat([assignments, flip_df], ignore_index=True)

    # Shuffle
    assignments = assignments.sample(frac=1, random_state=random_seed).reset_index(drop=True)

    print(f"  Total rows (with injected issues) : {len(assignments):,}")
    print(f"  Unique user_ids                   : {assignments['user_id'].nunique():,}")
    print(f"  Duplicate rows injected           : {n_duplicates}")
    print(f"  Users in both variants injected   : {n_both_variants}")

    return assignments


# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL: clean assignments (for use during simulation only)
# ─────────────────────────────────────────────────────────────────────────────

def _clean_assignments_for_simulation(
    assignments_raw: pd.DataFrame,
    random_seed: int = 42,
) -> pd.DataFrame:
    """
    Removes injected data quality issues so events/orders can be simulated
    against a valid assignment table.  Notebook 03 will redo this officially.
    """
    # Remove duplicate rows
    clean = assignments_raw.drop_duplicates(
        subset=["user_id", "variant"], keep="first"
    ).copy()

    # Remove users assigned to both variants
    variant_counts    = clean.groupby("user_id")["variant"].nunique()
    both_variant_uids = variant_counts[variant_counts > 1].index
    clean = clean[~clean["user_id"].isin(both_variant_uids)].copy()

    # One row per user
    clean = clean.drop_duplicates(subset="user_id", keep="first").reset_index(drop=True)

    print(f"  Users after cleaning : {len(clean):,}")
    print(f"    Control            : {(clean['variant'] == 'control').sum():,}")
    print(f"    Treatment          : {(clean['variant'] == 'treatment').sum():,}")

    return clean


# ─────────────────────────────────────────────────────────────────────────────
# FUNCTION: simulate events and orders
# ─────────────────────────────────────────────────────────────────────────────

def simulate_events_and_orders(
    users: pd.DataFrame,
    assignments_clean: pd.DataFrame,
    orders_base: pd.DataFrame,
    assignment_date: pd.Timestamp,
    analysis_window_days: int,
    assumptions: dict,
    rng: np.random.Generator,
) -> tuple:
    """
    Simulate post-assignment events and orders for every assigned user.
    Also injects pre-assignment events for leakage testing.

    Funnel structure
    ----------------
    page_view → product_view → add_to_cart (80%) → checkout_start (70%)
        → purchase (only for converters)

    Treatment effect is applied at the checkout_start → purchase step:
    treatment users have a higher probability of completing the purchase.

    Returns
    -------
    (events_df, orders_df)
    """
    analysis_end = assignment_date + pd.Timedelta(days=analysis_window_days)

    # Revenue reference: distribution from real pre-period orders
    pre_orders = orders_base[orders_base["order_time"] < assignment_date]
    revenue_ref = pre_orders["revenue"].values

    # Indexed lookup
    users_idx = users.set_index("user_id")

    all_events = []
    all_orders = []
    event_counter = 0
    order_counter = 0

    def make_event(uid, etime, etype, session_id, device, channel):
        nonlocal event_counter
        event_counter += 1
        return {
            "event_id":   f"EVT_{event_counter:08d}",
            "user_id":    uid,
            "event_time": etime,
            "event_type": etype,
            "session_id": session_id,
            "device":     device,
            "channel":    channel,
        }

    def make_order(uid, otime, revenue, discount_used):
        nonlocal order_counter
        order_counter += 1
        return {
            "order_id":      f"SIM_{order_counter:06d}",
            "user_id":       uid,
            "order_time":    otime,
            "revenue":       round(revenue, 2),
            "discount_used": int(discount_used),
        }

    # ── Pre-assignment events (leakage bait) ─────────────────────────────────
    n_pre      = assumptions["injected_issues"]["pre_assignment_events"]
    pre_users  = users["user_id"].sample(n=min(500, len(users)), random_state=42).values
    eppu       = n_pre // len(pre_users)
    remainder  = n_pre % len(pre_users)

    for i, uid in enumerate(pre_users):
        n_ev = eppu + (1 if i < remainder else 0)
        try:
            device  = users_idx.loc[uid, "device"]
            channel = users_idx.loc[uid, "acquisition_channel"]
        except KeyError:
            device, channel = "Web", "Direct"

        for j in range(n_ev):
            days_before = int(rng.integers(1, 90))
            t = assignment_date - pd.Timedelta(days=days_before)
            t += pd.Timedelta(seconds=int(rng.integers(0, 86400)))
            all_events.append(make_event(uid, t, "page_view", f"PRE_{uid}_{j}", device, channel))

    # ── Post-assignment events for each assigned user ─────────────────────────
    merged = users.merge(
        assignments_clean[["user_id", "variant"]], on="user_id", how="inner"
    )

    for _, row in merged.iterrows():
        uid     = row["user_id"]
        variant = row["variant"]
        device  = row["device"]
        channel = row["acquisition_channel"]
        segment = row["customer_segment"]

        # Conversion probabilities
        base = SEGMENT_BASE_CONVERSION.get(segment, 0.30)
        base = base * DEVICE_MODIFIER.get(device, 1.0) * CHANNEL_MODIFIER.get(channel, 1.0)
        base = max(0.01, min(0.95, base))

        device_lift = assumptions["lift_by_device"].get(device, 0.08)
        treat_p     = min(0.99, base * (1 + device_lift))
        conv_p      = treat_p if variant == "treatment" else base
        converted   = bool(rng.random() < conv_p)

        # Primary browsing session
        days_off = int(rng.integers(1, analysis_window_days - 1))
        t0  = assignment_date + pd.Timedelta(days=days_off)
        sid = f"SES_{uid}_{days_off}"

        # page_view and product_view (always)
        all_events.append(make_event(uid, t0, "page_view", sid, device, channel))
        t0 += pd.Timedelta(seconds=int(rng.integers(30, 120)))
        all_events.append(make_event(uid, t0, "product_view", sid, device, channel))

        # add_to_cart: 80% chance
        if rng.random() < 0.80:
            t0 += pd.Timedelta(seconds=int(rng.integers(60, 180)))
            all_events.append(make_event(uid, t0, "add_to_cart", sid, device, channel))

            # checkout_start: 70% of cart adders
            if rng.random() < 0.70:
                t0 += pd.Timedelta(seconds=int(rng.integers(60, 180)))
                all_events.append(make_event(uid, t0, "checkout_start", sid, device, channel))

                # purchase: only if user converts
                if converted:
                    t0 += pd.Timedelta(seconds=int(rng.integers(60, 300)))
                    all_events.append(make_event(uid, t0, "purchase", sid, device, channel))

                    rev = float(rng.choice(revenue_ref))
                    if variant == "treatment":
                        rev *= (1 + assumptions["revenue_per_user_lift_relative"])

                    disc_p = (
                        0.06 if channel == "Paid Social" and variant == "treatment"
                        else 0.02 if channel == "Paid Social"
                        else 0.04
                    )
                    all_orders.append(make_order(uid, t0, rev, bool(rng.random() < disc_p)))
                    continue  # done with this user

        # Converter who dropped off the funnel above → give them a second session
        if converted:
            days_off2 = int(rng.integers(1, analysis_window_days - 1))
            t1  = assignment_date + pd.Timedelta(days=days_off2)
            sid2 = f"SES_{uid}_{days_off2}_B"

            for et in ["page_view", "product_view", "add_to_cart", "checkout_start"]:
                t1 += pd.Timedelta(seconds=int(rng.integers(30, 180)))
                all_events.append(make_event(uid, t1, et, sid2, device, channel))

            t1 += pd.Timedelta(seconds=int(rng.integers(60, 300)))
            all_events.append(make_event(uid, t1, "purchase", sid2, device, channel))

            rev = float(rng.choice(revenue_ref))
            if variant == "treatment":
                rev *= (1 + assumptions["revenue_per_user_lift_relative"])

            disc_p = (
                0.06 if channel == "Paid Social" and variant == "treatment"
                else 0.02 if channel == "Paid Social"
                else 0.04
            )
            all_orders.append(make_order(uid, t1, rev, bool(rng.random() < disc_p)))

    events_df = pd.DataFrame(all_events)
    orders_df  = pd.DataFrame(all_orders)

    if not events_df.empty:
        events_df["event_time"] = pd.to_datetime(events_df["event_time"])
    if not orders_df.empty:
        orders_df["order_time"] = pd.to_datetime(orders_df["order_time"])

    return events_df, orders_df