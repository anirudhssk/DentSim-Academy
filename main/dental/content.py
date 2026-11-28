"""Static learning content: hazards, theory and procedure briefs."""

from __future__ import annotations

HAZARDS = [
    {
        "icon": "💉",
        "title": "Needle-stick & anaesthesia errors",
        "level": "High",
        "tone": "red",
        "body": (
            "Rushing the injection risks depositing into the wrong tissue, skipping aspiration, or "
            "missing the allergy and medical-history check. Patients can suffer nerve injury, "
            "haematoma or an inadequately numbed field."
        ),
    },
    {
        "icon": "🦷",
        "title": "Wrong-site or excessive-force extraction",
        "level": "High",
        "tone": "red",
        "body": (
            "Low-effort practice trains the hand to pull hard instead of luxating along the root axis. "
            "In clinic that means fractured roots, damaged adjacent teeth, torn gingiva and prolonged bleeding."
        ),
    },
    {
        "icon": "🔩",
        "title": "Over-drilled implant osteotomy",
        "level": "Critical",
        "tone": "red",
        "body": (
            "A few extra seconds with the drill can burn bone or oversize the socket. The implant then "
            "lacks primary stability and may fail months later - a preventable complication."
        ),
    },
    {
        "icon": "🦠",
        "title": "Incomplete root canal cleaning",
        "level": "Critical",
        "tone": "amber",
        "body": (
            "Skipping canal negotiation, irrigation or proper shaping leaves bacteria and debris. "
            "The result is post-treatment pain, periapical lesions and a difficult revision procedure."
        ),
    },
    {
        "icon": "🧠",
        "title": "Decision fatigue under pressure",
        "level": "Medium",
        "tone": "amber",
        "body": (
            "Students who skim theory hesitate more, change instruments repeatedly and ignore warnings. "
            "Under real patient pressure those same habits become unsafe clinical decisions."
        ),
    },
    {
        "icon": "📉",
        "title": "False confidence from passive reading",
        "level": "Medium",
        "tone": "amber",
        "body": (
            "Watching a procedure is not the same as performing it. Without deliberate, measured "
            "repetition, depth and pressure errors stay invisible until they hurt a patient."
        ),
    },
]

PROCEDURE_THEORY = [
    {
        "id": "anesthesia",
        "number": "01",
        "icon": "💉",
        "title": "Local Anaesthesia Infiltration",
        "duration": "8 min read",
        "summary": "Predictable comfort starts with a careful check, a correct needle path and an unhurried injection.",
        "sections": [
            (
                "Before you touch the syringe",
                "Confirm identity, allergies, medical history and current medication. Explain the injection, "
                "obtain consent and choose the correct cartridge, needle length and site. A missed check is never minor.",
            ),
            (
                "Anatomy that matters",
                "For a maxillary infiltration, deposit solution near the mucobuccal fold above the target tooth apex. "
                "Approach at roughly 45 degrees, bevel toward bone, and never contact periosteum aggressively.",
            ),
            (
                "The slow technique",
                "Advance gently, aspirate before depositing, then inject roughly 1-2 mL over 30-60 seconds. "
                "Rapid pressure causes pain and tissue trauma; aspirating again during larger deposits improves safety.",
            ),
            (
                "Verify the block",
                "Wait for onset (usually 2-5 minutes) and test with an explorer or cotton pliers. Document the agent, "
                "volume, site and the patient's response.",
            ),
        ],
        "key_points": ["Check allergy + history first", "Aspirate before depositing", "Inject slowly, watch pressure", "Confirm numbness before starting"],
    },
    {
        "id": "extraction",
        "number": "02",
        "icon": "🦷",
        "title": "Simple Tooth Extraction",
        "duration": "10 min read",
        "summary": "Controlled luxation along the root axis beats brute force every single time.",
        "sections": [
            (
                "Case selection",
                "Review the radiograph, confirm the tooth, check mobility and surrounding tissues. The wrong tooth is a "
                "never-event - verify the tooth number before you begin.",
            ),
            (
                "Instrument choice",
                "Use a scaler or explorer to release the gingival attachment, then the correctly shaped forceps for the "
                "tooth group. The beaks should grip the crown at the cervical line, not the root or a restoration.",
            ),
            (
                "Luxation",
                "Apply slow, controlled buccal and lingual pressure in a rocking motion. Feel the periodontal ligament give. "
                "Small controlled movements expand the socket and preserve bone.",
            ),
            (
                "Removal & haemostasis",
                "Traction follows the long axis of the root. Once delivered, place gauze immediately and apply firm pressure. "
                "Check the socket, manage bleeding and give clear post-op instructions.",
            ),
        ],
        "key_points": ["Verify the tooth", "Release the gum first", "Rock gently - never lever hard", "Gauze pressure immediately"],
    },
    {
        "id": "implant",
        "number": "03",
        "icon": "🔩",
        "title": "Implant Osteotomy & Placement",
        "duration": "12 min read",
        "summary": "Depth, axis and temperature control decide whether the fixture integrates or fails.",
        "sections": [
            (
                "Planning",
                "Assess bone volume with imaging, choose fixture diameter and length, and mark the site. The "
                "prosthetic-driven position matters more than where bone happens to be convenient.",
            ),
            (
                "Pilot drill",
                "Start with a small pilot drill at the marked entry point. Keep the handpiece coaxial with the planned implant "
                "axis. Intermittent drilling and copious irrigation keep bone below the thermal necrosis threshold.",
            ),
            (
                "Sequential drilling & depth",
                "Enlarge with graded drills to the planned depth. Use stops and check depth repeatedly. Over-drilling is "
                "irreversible - you can always remove more bone, never put it back.",
            ),
            (
                "Fixture insertion",
                "Place the implant with controlled torque. Confirm primary stability, remove the driver and close the site. "
                "Over-tightening can crush the bone-implant interface.",
            ),
        ],
        "key_points": ["Mark before drilling", "Stay coaxial with the plan", "Irrigate - avoid thermal damage", "Never over-drill the socket"],
    },
    {
        "id": "rootcanal",
        "number": "04",
        "icon": "🌀",
        "title": "Root Canal Treatment (Start to Finish)",
        "duration": "15 min read",
        "summary": "Access, locate, shape, clean, fill and seal - each stage protects the next.",
        "sections": [
            (
                "Access cavity",
                "Remove the roof of the pulp chamber completely and deroof the canal orifices. Incomplete access is the most "
                "common reason canals are missed.",
            ),
            (
                "Locate & negotiate",
                "Use an explorer and small files to find every canal. Work to working length with an apex locator and confirm "
                "with a radiograph. Never force a file against resistance.",
            ),
            (
                "Shape & irrigate",
                "Shape progressively with controlled filing and thorough irrigation. Irrigation is what actually disinfects; "
                "the shape delivers it and allows the fill.",
            ),
            (
                "Obturation & restoration",
                "Dry the canal, place the master cone and condense gutta-percha to working length. A definitive coronal seal "
                "protects the treatment. Verify with a final radiograph.",
            ),
        ],
        "key_points": ["Complete the access cavity", "Find every canal", "Irrigate generously", "Seal the tooth immediately"],
    },
]

PROCEDURES = {
    "anesthesia": {
        "name": "Anaesthesia injection",
        "icon": "💉",
        "duration": "6-9 steps",
        "description": "Infiltration, aspiration and slow deposition with live pressure feedback.",
        "tools": ["Syringe", "Explorer", "Mouth mirror"],
        "locked": False,
    },
    "extraction": {
        "name": "Tooth removal",
        "icon": "🦷",
        "duration": "6 steps",
        "description": "Release, luxate and deliver along the root axis, then control bleeding.",
        "tools": ["Scaler", "Forceps", "Gauze", "Mirror"],
        "locked": False,
    },
    "implant": {
        "name": "Implant placement",
        "icon": "🔩",
        "duration": "5 steps",
        "description": "Plan, pilot drill, irrigate, seat the fixture and inspect the site.",
        "tools": ["Handpiece", "Irrigator", "Implant driver", "Mirror"],
        "locked": False,
    },
    "rootcanal": {
        "name": "Root canal treatment",
        "icon": "🌀",
        "duration": "7 steps",
        "description": "Access, locate, shape, irrigate, obturate and seal. Unlocks after the gate.",
        "tools": ["Handpiece", "Explorer", "Endo file", "Irrigator", "Gutta-percha", "Mirror"],
        "locked": True,
    },
}

LAB_CONTROLS = [
    ("Rotate", "Left-drag anywhere on the mouth while no tool is held."),
    ("Zoom", "Scroll to move from the face to the gums to a single tooth."),
    ("Carry", "Click a tool in the carrier, or drag it onto the mouth."),
    ("Guide", "The instrument follows your pointer and turns with its direction."),
]
