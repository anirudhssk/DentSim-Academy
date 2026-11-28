/* Static learning content for the Dental Skills Lab. */
(function (global) {
  'use strict';

  const HAZARDS = [
    {
      icon: '⚠️',
      title: 'Needle-stick & local anaesthesia errors',
      level: 'High',
      body: 'Rushing the injection step risks injecting into the wrong tissue, aspirating incorrectly, or missing the allergy / medical-history check. Patients can suffer nerve injury, haematoma, or an inadequately numbed field.',
      colour: 'red'
    },
    {
      icon: '🦷',
      title: 'Wrong-site or excessive-force extraction',
      level: 'High',
      body: 'Low-effort practice trains the hand to "pull hard" instead of luxating along the root axis. In clinic this means fractured roots, damaged adjacent teeth, torn gingiva and prolonged bleeding.',
      colour: 'red'
    },
    {
      icon: '🔩',
      title: 'Over-drilled implant osteotomy',
      level: 'Critical',
      body: 'A few extra seconds with the drill can burn bone (thermal necrosis) or oversize the socket. The implant then lacks primary stability and may fail months later — a preventable complication.',
      colour: 'red'
    },
    {
      icon: '🦠',
      title: 'Incomplete root canal cleaning',
      level: 'Critical',
      body: 'Skipping canal negotiation, irrigation or proper shaping leaves bacteria and debris. The result is post-treatment pain, periapical lesions and the need for a difficult revision procedure.',
      colour: 'amber'
    },
    {
      icon: '🧠',
      title: 'Decision fatigue under pressure',
      level: 'Medium',
      body: 'Students who skim theory hesitate more, change instruments repeatedly and ignore warnings. Under real patient pressure those same habits become unsafe clinical decisions.',
      colour: 'amber'
    },
    {
      icon: '📉',
      title: 'False confidence from passive reading',
      level: 'Medium',
      body: 'Watching a procedure is not the same as performing it. Without deliberate, measured repetition, depth errors and pressure errors stay invisible until they hurt a patient.',
      colour: 'amber'
    }
  ];

  const PROCEDURE_THEORY = [
    {
      id: 'anesthesia',
      number: '01',
      title: 'Local Anaesthesia Infiltration',
      duration: '8 min read',
      summary: 'Predictable comfort starts with a careful check, a correct needle path and an unhurried injection.',
      sections: [
        { h: 'Before you touch the syringe', p: 'Confirm identity, allergies, medical history and current medication. Explain the injection, obtain consent and choose the correct cartridge, needle length and site. A missed check is never "minor".' },
        { h: 'Anatomy that matters', p: 'For a maxillary infiltration, deposit solution near the mucobuccal fold above the target tooth apex. The needle should approach at roughly 45°, bevel toward bone, and never contact periosteum aggressively.' },
        { h: 'The slow technique', p: 'Advance gently, aspirate before depositing, then inject roughly 1–2 mL over 30–60 seconds. Rapid pressure causes pain and tissue trauma; aspirating again during larger deposits improves safety.' },
        { h: 'Verify the block', p: 'Wait for onset (usually 2–5 minutes) and test with an explorer or cotton pliers. Document the agent, volume, site and the patient’s response.' }
      ],
      keyPoints: ['Check allergy + history first', 'Aspirate before depositing', 'Inject slowly, watch pressure', 'Confirm numbness before starting']
    },
    {
      id: 'extraction',
      number: '02',
      title: 'Simple Tooth Extraction',
      duration: '10 min read',
      summary: 'Controlled luxation along the root axis beats brute force every single time.',
      sections: [
        { h: 'Case selection', p: 'Review the radiograph, confirm the tooth, check mobility and surrounding tissues. The wrong tooth is a never-event — verify with the student mentor before you begin.' },
        { h: 'Instrument choice', p: 'Use a scaler or explorer to release the gingival attachment, then the correctly shaped forceps for the tooth group. The beaks should grip the crown at the cervical line, not the root or restoration.' },
        { h: 'Luxation', p: 'Apply slow, controlled buccal and lingual pressure in a rocking motion. Feel the periodontal ligament give. Small controlled movements expand the socket and preserve bone.' },
        { h: 'Removal & haemostasis', p: 'Traction follows the long axis of the root. Once delivered, place gauze immediately and apply firm pressure. Check the socket, manage bleeding, and give clear post-op instructions.' }
      ],
      keyPoints: ['Verify the tooth', 'Release the gum first', 'Rock gently — never lever hard', 'Gauze pressure immediately']
    },
    {
      id: 'implant',
      number: '03',
      title: 'Implant Osteotomy & Placement',
      duration: '12 min read',
      summary: 'Depth, axis and temperature control decide whether the fixture integrates or fails.',
      sections: [
        { h: 'Planning', p: 'Assess bone volume with imaging, choose fixture diameter/length and mark the site. The prosthetic-driven position matters more than where bone happens to be convenient.' },
        { h: 'Pilot drill', p: 'Start with a small pilot drill at the marked entry point. Keep the handpiece coaxial with the planned implant axis. Intermittent drilling and copious irrigation keep bone below the thermal necrosis threshold.' },
        { h: 'Sequential drilling & depth', p: 'Enlarge with graded drills to the planned depth. Use stops and check depth repeatedly. Over-drilling is irreversible — you can always remove more bone, never put it back.' },
        { h: 'Fixture insertion', p: 'Place the implant with controlled torque. Confirm primary stability, remove the driver, and close the site. Over-tightening can crush the bone-implant interface.' }
      ],
      keyPoints: ['Mark before drilling', 'Stay coaxial with the plan', 'Irrigate — avoid thermal damage', 'Never over-drill the socket']
    },
    {
      id: 'rootcanal',
      number: '04',
      title: 'Root Canal Treatment (Start to Finish)',
      duration: '15 min read',
      summary: 'Access, locate, shape, clean, fill and seal — each stage protects the next.',
      sections: [
        { h: 'Access cavity', p: 'Remove the roof of the pulp chamber completely and derive the canal orifices. Incomplete access is the most common reason canals are missed.' },
        { h: 'Locate & negotiate', p: 'Use an explorer and small files to find every canal. Work to working length with an apex locator and confirm with a radiograph. Never force a file against resistance.' },
        { h: 'Shape & irrigate', p: 'Shape progressively with controlled filing and thorough irrigation. Irrigation is what actually disinfects; the shape delivers it and allows the fill.' },
        { h: 'Obturation & restoration', p: 'Dry the canal, place the master cone and condense gutta-percha to working length. A definitive coronal seal protects the treatment. Verify with a final radiograph.' }
      ],
      keyPoints: ['Complete the access cavity', 'Find every canal', 'Irrigate generously', 'Seal the tooth immediately']
    }
  ];

  const METRIC_INFO = {
    instrument_selection_accuracy_pct: { label: 'Instrument selection', unit: '%', good: 92, higherBetter: true, tip: 'Choose the exact instrument asked for in the current step.' },
    depth_deviation_mm_simulated: { label: 'Depth deviation', unit: ' mm', good: 0.35, higherBetter: false, tip: 'Keep the tip on the highlighted target and approach along the guide axis.' },
    overdrill_events_simulated: { label: 'Over-drill events', unit: '', good: 0, higherBetter: false, tip: 'Release the mouse as soon as the depth gauge reaches the target.' },
    pressure_violation_events_simulated: { label: 'Pressure violations', unit: '', good: 0, higherBetter: false, tip: 'Move the pointer slowly during an active hold; fast jerks count as excessive force.' },
    missed_anaesthesia_check_simulated: { label: 'Missed safety checks', unit: '', good: 0, higherBetter: false, tip: 'Complete the pre-check before picking up the syringe.' },
    bleeding_control_delay_sec_simulated: { label: 'Bleeding control delay', unit: ' s', good: 3, higherBetter: false, tip: 'Apply gauze pressure immediately after the tooth is delivered.' },
    hesitation_count: { label: 'Hesitations', unit: '', good: 1, higherBetter: false, tip: 'Keep moving with purpose — long pauses are counted.' },
    tool_changes: { label: 'Tool changes', unit: '', good: 5, higherBetter: false, tip: 'Return tools to the carrier and pick the right one the first time.' },
    warning_ack_rate_pct: { label: 'Warning acknowledgement', unit: '%', good: 95, higherBetter: true, tip: 'Read and acknowledge every warning prompt.' },
    procedure_time_sec: { label: 'Procedure time', unit: ' s', good: 120, higherBetter: false, tip: 'Work steadily — unnecessary delay lowers efficiency.' },
    high_risk_attempt: { label: 'High-risk attempts', unit: '', good: 0, higherBetter: false, tip: 'Do not operate on the wrong site or use a dangerous instrument.' }
  };

  global.DentalContent = { HAZARDS, PROCEDURE_THEORY, METRIC_INFO };
})(window);
