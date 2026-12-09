"""Pocket Wellness Coach tracking schema - semantido sample implementation.

A synthetic wellness-tracking subset for the coach's activity, nutrition and
body data. It deliberately encodes the three text-to-SQL failure modes the
benchmark targets:

1. Bridge fan-out - session_members links a logged session to members in
                         multiple roles; naive joins double-count energy.
2. Sign conventions - energy_amount is always positive; whether it was
                         burned or eaten lives in the `direction` code
                         (BURN/INTAKE).
3. Amount ambiguity - energy (per session), net balance (per member-day)
                         and planned target (per booking) are distinct
                         measures on three tables.
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    Boolean,
)
from sqlalchemy.orm import relationship

from semantido import semantic_table, SemanticDeclarativeBase
from semantido.generators.semantic_layer import PrivacyLevel, TimeGrain


@semantic_table(
    description=(
        "People with a Pocket Wellness Coach account. One row per member. "
        "Includes both ordinary members and members who also act as coaches."
    ),
    synonyms=["user", "account holder", "person", "athlete"],
    business_context=(
        "activity_level drives the coach's daily energy targets: SEDENTARY, "
        "ACTIVE or ATHLETE scale the maintenance goal the balance is measured "
        "against."
    ),
    application_context="Reference data - updated when a member edits their profile.",
)
class Member(SemanticDeclarativeBase):
    """A person with a wellness account, identified by a stable health id."""

    __tablename__ = "members"

    member_id = Column(Integer, primary_key=True)
    health_id = Column(String(32), nullable=False, unique=True)
    display_name = Column(String(255), nullable=False)
    activity_level = Column(String(12), nullable=False)
    region = Column(String(2), nullable=False)
    is_coach = Column(Boolean, nullable=False, default=False)

    health_id_description = "Stable opaque member identifier (not an email)."
    health_id_concept = "health_id"
    health_id_synonyms = ["member id", "user id"]
    health_id_sample_values = ["usr_7f3b9c1a", "usr_2e8d4a60"]
    health_id_privacy_level = PrivacyLevel.INTERNAL

    display_name_description = "The member's chosen display name."
    display_name_privacy_level = PrivacyLevel.CONFIDENTIAL

    activity_level_description = (
        "Self-reported baseline activity level: SEDENTARY, ACTIVE or ATHLETE."
    )
    activity_level_sample_values = ["SEDENTARY", "ACTIVE", "ATHLETE"]
    activity_level_synonyms = ["fitness level", "activity classification"]

    region_description = "ISO 3166-1 alpha-2 region, used to pick units and locale."
    region_sample_values = ["GB", "US", "DE", "FR"]

    is_coach_description = (
        "True when the member also runs sessions for others as a coach."
    )

    session_roles = relationship("SessionMember", back_populates="member")


@semantic_table(
    description=(
        "Catalog of loggable activities and foods. One row per catalog item "
        "(or an internal id for a member's custom activity without a code)."
    ),
    synonyms=["exercise", "food item", "catalog item"],
    business_context=(
        "activity_category follows the app catalog taxonomy (CARDIO, STRENGTH, "
        "MOBILITY, NUTRITION). met_code is the Compendium of Physical "
        "Activities code used to estimate energy burn."
    ),
)
class Activity(SemanticDeclarativeBase):
    """A loggable activity or food in the catalog."""

    __tablename__ = "activities"

    activity_id = Column(Integer, primary_key=True)
    activity_code = Column(String(16))
    activity_category = Column(String(12), nullable=False)
    met_code = Column(String(6))
    energy_unit = Column(String(4), nullable=False)

    activity_code_description = (
        "Catalog code for the activity. NULL for a member's custom activity "
        "with no catalog entry; such rows are identified by activity_id only."
    )
    activity_code_concept = "activity_code"
    activity_code_sample_values = ["EX-RUN-001", "FD-OAT-220"]

    activity_category_description = (
        "App catalog category: CARDIO, STRENGTH, MOBILITY or NUTRITION."
    )
    activity_category_sample_values = ["CARDIO", "STRENGTH", "NUTRITION"]
    activity_category_synonyms = ["activity type"]

    met_code_description = "Compendium of Physical Activities MET code."
    energy_unit_description = "Unit the energy amounts are recorded in."
    energy_unit_sample_values = ["KCAL", "KJ"]

    logs = relationship("ActivityLog", back_populates="activity")


@semantic_table(
    description=(
        "Logged wellness sessions (current state). One row per session uid "
        "representing the latest state of a logged activity or meal."
    ),
    synonyms=["logs", "sessions", "activity entries", "workout log"],
    sql_filters=["entry_type != 'E'  -- exclude deleted log entries"],
    business_context=(
        "energy_amount is ALWAYS POSITIVE regardless of direction. Whether "
        "the energy was expended or consumed is in `direction` (BURN = "
        "expended, INTAKE = consumed). Never infer sign from the amount. To "
        "total a member's energy, join members via session_members and filter "
        "role = 'OWNER' to avoid fan-out."
    ),
    application_context=(
        "Sourced from device sync and manual entry; current-state view."
    ),
    time_dimension="logged_at",
)
class ActivityLog(SemanticDeclarativeBase):
    """Latest state of a logged wellness session."""

    __tablename__ = "activity_logs"

    log_id = Column(Integer, primary_key=True)
    session_uid = Column(String(36), nullable=False, unique=True)
    activity_id = Column(
        Integer, ForeignKey("activities.activity_id"), nullable=False
    )
    logged_at = Column(DateTime, nullable=False)
    session_date = Column(Date, nullable=False)
    energy_amount = Column(Numeric(10, 2), nullable=False)
    direction = Column(String(6), nullable=False)
    entry_type = Column(String(1), nullable=False)
    device_synced = Column(Boolean, nullable=False, default=False)
    source_app = Column(String(16))
    created_at = Column(DateTime, nullable=False)

    session_uid_description = "Unique id of one logged session."
    session_uid_concept = "session_uid"
    session_uid_synonyms = ["session id", "log id"]
    session_uid_privacy_level = PrivacyLevel.INTERNAL

    logged_at_description = (
        "UTC timestamp when the session was recorded. Primary business time axis."
    )
    logged_at_time_grain = TimeGrain.SECOND
    logged_at_synonyms = ["log time", "recorded at"]

    session_date_description = "Calendar date the activity or meal happened."
    session_date_is_time_dimension = True
    session_date_time_grain = "day"

    energy_amount_description = (
        "Energy of the session in energy_unit (kcal). Always positive; whether "
        "it was burned or eaten is given by `direction`, never by sign."
    )
    energy_amount_concept = "energy"
    energy_amount_synonyms = ["calories", "kcal", "energy"]
    energy_amount_application_rules = [
        "Never SUM across both session_members roles - double counts.",
        "Sign is always positive; use direction for burn/intake split.",
    ]

    direction_description = (
        "Side of the log: BURN (energy expended) or INTAKE (energy consumed)."
    )
    direction_sample_values = ["BURN", "INTAKE"]
    direction_synonyms = ["log type", "burn/intake"]

    entry_type_description = (
        "State of the latest log entry: N=New, M=Modify, C=Cancel, E=Deleted, "
        "R=Correction."
    )
    entry_type_sample_values = ["N", "M", "C"]

    device_synced_description = "True when synced from a wearable, not entered by hand."
    source_app_description = (
        "Source of the log: 'WATCH', 'PHONE' or 'MANUAL'. NULL if unknown."
    )
    created_at_description = "Row load timestamp (ETL audit only)."

    activity = relationship("Activity", back_populates="logs")
    activity_relationship_description = "The catalog activity this session logged"
    members = relationship("SessionMember", back_populates="log")


@semantic_table(
    description=(
        "Bridge table assigning members to a logged session in specific "
        "roles. A session has at least one OWNER row, plus optional "
        "PARTICIPANT and COACH rows for a group session."
    ),
    synonyms=["session roster", "session participants"],
    business_context=(
        "This is a fan-out bridge: joining activity_logs to session_members "
        "multiplies session rows by the number of members. Aggregations over "
        "energy MUST filter on a single role (usually 'OWNER')."
    ),
)
class SessionMember(SemanticDeclarativeBase):
    """Role-qualified link between a logged session and a member."""

    __tablename__ = "session_members"

    session_member_id = Column(Integer, primary_key=True)
    log_id = Column(Integer, ForeignKey("activity_logs.log_id"), nullable=False)
    member_id = Column(
        Integer, ForeignKey("members.member_id"), nullable=False
    )
    role = Column(String(12), nullable=False)

    member_id_concept = "member.account"
    member_id_description = (
        "The account-holder member on this session. NOT interchangeable with "
        "the booking party on coaching_sessions, even when the same person "
        "occupies both roles."
    )

    role_description = (
        "Role of the member on the session: OWNER, PARTICIPANT or COACH."
    )
    role_sample_values = ["OWNER", "PARTICIPANT", "COACH"]
    role_application_rules = [
        "Always filter to one role before aggregating energy.",
    ]

    log = relationship("ActivityLog", back_populates="members")
    member = relationship("Member", back_populates="session_roles")


@semantic_table(
    description=(
        "Daily net energy balance per member. One row per member per day: "
        "intake minus burn, measured against the member's maintenance goal."
    ),
    synonyms=["energy balance", "net energy", "daily balance"],
    business_context=(
        "net_energy is SIGNED from the member's goal: positive = surplus "
        "(above maintenance), negative = deficit (below). This differs from "
        "energy_amount on activity_logs, which is unsigned. 'Am I in deficit?' "
        "questions mean balance, not raw energy."
    ),
    time_dimension="balance_date",
)
class EnergyBalance(SemanticDeclarativeBase):
    """Signed daily net energy balance for a member."""

    __tablename__ = "energy_balances"

    balance_id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.member_id"), nullable=False)
    balance_date = Column(Date, nullable=False)
    net_energy = Column(Numeric(10, 2), nullable=False)
    balance_unit = Column(String(4), nullable=False)
    balance_source = Column(String(4), nullable=False)
    updated_at = Column(DateTime, nullable=False)

    balance_date_description = "Calendar date of the balance."
    balance_date_time_grain = TimeGrain.DAY

    net_energy_description = (
        "Signed daily net energy (intake minus burn) against maintenance. "
        "Positive = surplus; negative = deficit."
    )
    net_energy_concept = "balance"
    net_energy_synonyms = ["net energy", "energy balance", "surplus/deficit"]
    net_energy_application_rules = [
        "Signed - do not take ABS() unless the question asks for gross energy.",
        "For 'today's balance' use the latest balance_date per member.",
    ]

    balance_unit_description = "Unit of net_energy (KCAL or KJ)."
    balance_source_description = "MEAS = measured from logs, EST = estimated."
    balance_source_sample_values = ["MEAS", "EST"]
    updated_at_description = "Row update timestamp (ETL audit only)."

    member = relationship("Member")
    member_relationship_description = "The member this daily balance belongs to"


@semantic_table(
    description=(
        "Booked coaching sessions. Transaction-level bookings on the "
        "schedule - related to but distinct from logged sessions (a booking "
        "is a plan; a log is what happened)."
    ),
    synonyms=["bookings", "coaching bookings", "scheduled sessions"],
    sql_filters=["booking_status = 'BOOK'  -- confirmed bookings only"],
    business_context=(
        "target_energy and planned_minutes are per the coaching plan: target "
        "is the planned burn and excludes warm-up. coach_id/member_id are "
        "member references, not signed quantities - do not infer anything from "
        "a sign."
    ),
    time_dimension="booked_at",
)
class CoachingSession(SemanticDeclarativeBase):
    """A booked coaching session on the schedule."""

    __tablename__ = "coaching_sessions"

    coaching_session_id = Column(Integer, primary_key=True)
    booking_ref = Column(String(36), nullable=False, unique=True)
    activity_id = Column(
        Integer, ForeignKey("activities.activity_id"), nullable=False
    )
    coach_id = Column(
        Integer, ForeignKey("members.member_id"), nullable=False
    )
    member_id = Column(
        Integer, ForeignKey("members.member_id"), nullable=False
    )
    booked_at = Column(DateTime, nullable=False)
    target_energy = Column(Numeric(10, 2), nullable=False)

    coach_id_concept = "party.booking"
    coach_id_description = "The coach on the booking. Not the account member."
    member_id_concept = "party.booking"
    member_id_description = "The client on the booking. Not the account member."
    planned_minutes = Column(Numeric(10, 2), nullable=False)
    source_app = Column(String(16), nullable=False)
    booking_status = Column(String(4), nullable=False)

    booking_ref_description = "Booking reference for one scheduled session."
    booking_ref_concept = "booking_ref"
    booked_at_description = "UTC time the session is scheduled for. Primary time axis."
    booked_at_time_grain = TimeGrain.SECOND

    target_energy_description = (
        "Planned energy target (kcal) for the session, excluding warm-up."
    )
    target_energy_concept = "target"
    planned_minutes_description = (
        "Planned session length in minutes. Always positive; a plan, not an "
        "outcome."
    )
    planned_minutes_application_rules = [
        "Always positive; a plan value, not a logged result.",
    ]
    source_app_description = "Booking channel (e.g. 'APP', 'WEB')."
    booking_status_description = "Booking state: BOOK, CNCL or PEND."
    booking_status_sample_values = ["BOOK", "CNCL"]

    coach = relationship("Member", foreign_keys=[coach_id])
    coach_relationship_description = "The coach running the booked session"
    member = relationship("Member", foreign_keys=[member_id])
    member_relationship_description = "The client the session is booked for"
