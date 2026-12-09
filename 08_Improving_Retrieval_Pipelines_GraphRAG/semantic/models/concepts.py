"""Concept registry for the Pocket Wellness Coach tracking schema.

Semantics come before ontology: first say what a thing *is* in the context it
is used, then build the graph on top. This module is that argument in code.
Each concept below is a definition first - prose a domain expert would
recognize - and only then a node with edges.

The schema this registry describes encodes three classic text-to-SQL failure
modes. Two of them stop being prose warnings once the concepts are declared,
because the linter can then reject the query statically:

  * amount ambiguity - energy, balance and target are three different
    measures at three different grains, all stored as NUMERIC. Declared
    DISTINCT_FROM one another, so equating them is an SL009 error.

  * identifier grain - a session uid identifies a logged session, a booking
    reference identifies a planned booking, an activity code identifies a
    catalog item. Joining across them is an SL008 error.

The third, bridge fan-out, is *not* caught - see the note at the foot of
this file.
"""

from semantido import ConceptRegistry, OntologySource

registry = ConceptRegistry(namespace="wellness")
registry.add_source(
    OntologySource(
        name="wellness",
        namespace="urn:pocketwellness:tracking",
        version="1.0.0",
    )
)

# --- identifiers, each at its own grain ------------------------------------

health_id = registry.concept(
    "health_id",
    "Stable member identifier. Identifies a person, not a session and not a "
    "booking.",
    synonyms=["member id", "user id"],
    grain="person",
)

session_uid = registry.concept(
    "session_uid",
    "Identifier of one logged session - a single recorded activity or meal "
    "as it happened.",
    synonyms=["session id", "log id"],
    grain="session",
)

booking_ref = registry.concept(
    "booking_ref",
    "Reference for one booked coaching session. A booking is a plan on the "
    "schedule, so this is a different grain from a logged session: a booking "
    "may never be logged, and a log may have no booking.",
    synonyms=["booking reference"],
    grain="booking",
    distinct_from=session_uid,
)

activity_code = registry.concept(
    "activity_code",
    "Catalog code. Identifies one activity or food as cataloged, irrespective "
    "of when or by whom it is logged.",
    synonyms=["catalog code"],
    grain="catalog_item",
    distinct_from=session_uid,
)

# --- the member homonym ----------------------------------------------------

member_account = registry.concept(
    "member.account",
    "The account-holder member who owns logged wellness data. Appears on "
    "session_members as the OWNER of a session.",
    label="Member",
    synonyms=["member", "account holder", "user"],
    grain="person",
)

party_booking = registry.concept(
    "party.booking",
    "The coach or client on a coaching booking. A person booked onto a "
    "session is a party here - it is NOT the account-owner sense on "
    "session_members, even though the same person may occupy both roles.",
    label="Booking party",
    synonyms=["coach", "client", "booked party"],
    grain="person",
    distinct_from=member_account,
)

# --- the three amounts, which are not the same measure ---------------------

energy = registry.concept(
    "energy",
    "Unsigned energy of one logged session, per session. Not a daily balance "
    "and not a planned target. Whether it was burned or eaten lives in the "
    "direction code, never in the sign of this amount.",
    synonyms=["calories", "kcal"],
    grain="session",
)

balance = registry.concept(
    "balance",
    "Signed net energy for a member on a given day (intake minus burn). "
    "Changes daily while a logged session's energy does not.",
    synonyms=["net energy", "energy balance", "surplus/deficit"],
    grain="member_date",
    distinct_from=energy,
)

target = registry.concept(
    "target",
    "Planned energy target for a single booked session. Per booking, not per "
    "logged session.",
    synonyms=["planned energy", "energy goal"],
    grain="booking",
    distinct_from=[energy, balance],
)

__all__ = [
    "registry",
    "health_id",
    "session_uid",
    "booking_ref",
    "activity_code",
    "member_account",
    "party_booking",
    "energy",
    "balance",
    "target",
]

# --- what this registry does NOT protect you from -------------------------
#
# The bridge fan-out. session_members links one logged session to several
# members by role; joining activity_logs through it and summing energy
# multiplies every session by its member count. Both sides of that join carry
# member.account at person grain, so no shipped check sees it.
#
# Declaring a concept makes a class of error machine-checkable. It does not
# make every error machine-checkable, and an example that implied otherwise
# would be lying to you.
