/* Interactive 3D dental simulation lab. Requires vendor/three.min.js. */
(function (global) {
  'use strict';

  const THREE = global.THREE;
  const MM_PER_UNIT = 1.2;
  const HESITATION_AFTER_SEC = 4.5;

  const TOOLS = [
    { id: 'mirror', name: 'Mouth mirror', icon: '🪞', colour: '#8ecae6', hint: 'Inspect and retract' },
    { id: 'explorer', name: 'Explorer', icon: '🪝', colour: '#b8c4cf', hint: 'Feel surface & taps' },
    { id: 'syringe', name: 'Anaesthesia syringe', icon: '💉', colour: '#7fd7d0', hint: 'Local infiltration' },
    { id: 'scaler', name: 'Gingival scaler', icon: '🦷', colour: '#d9c48b', hint: 'Release gum attachment' },
    { id: 'forceps', name: 'Extraction forceps', icon: '✂️', colour: '#c4ccd6', hint: 'Grip and luxate' },
    { id: 'gauze', name: 'Gauze', icon: '🧽', colour: '#f2e6d0', hint: 'Bleeding control' },
    { id: 'drill', name: 'Surgical handpiece', icon: '🌀', colour: '#9fb4c7', hint: 'Osteotomy / access' },
    { id: 'irrigator', name: 'Irrigation syringe', icon: '💧', colour: '#78b9f2', hint: 'Cool & clean' },
    { id: 'implant', name: 'Implant driver', icon: '🔩', colour: '#d6b56d', hint: 'Seat the fixture' },
    { id: 'file', name: 'Endo file', icon: '📎', colour: '#e6a5b5', hint: 'Shape the canal' },
    { id: 'gutta', name: 'Gutta-percha carrier', icon: '🖊️', colour: '#f09a6b', hint: 'Obturate the canal' }
  ];

  const TOOTH_SPECS = [
    // Left side (distal to mesial): i = 0..6
    { kind: 'molar2',    w: 0.148, d: 0.145, h: 0.22, roots: 2 },
    { kind: 'molar1',    w: 0.158, d: 0.152, h: 0.23, roots: 2 },
    { kind: 'premolar2', w: 0.112, d: 0.118, h: 0.25, roots: 1 },
    { kind: 'premolar1', w: 0.112, d: 0.116, h: 0.26, roots: 1 },
    { kind: 'canine',    w: 0.110, d: 0.112, h: 0.29, roots: 1 },
    { kind: 'lateral',   w: 0.096, d: 0.090, h: 0.27, roots: 1 },
    { kind: 'central',   w: 0.112, d: 0.094, h: 0.28, roots: 1 },
    // Right side (mesial to distal): i = 7..13
    { kind: 'central',   w: 0.112, d: 0.094, h: 0.28, roots: 1 },
    { kind: 'lateral',   w: 0.096, d: 0.090, h: 0.27, roots: 1 },
    { kind: 'canine',    w: 0.110, d: 0.112, h: 0.29, roots: 1 },
    { kind: 'premolar1', w: 0.112, d: 0.116, h: 0.26, roots: 1 },
    { kind: 'premolar2', w: 0.112, d: 0.118, h: 0.25, roots: 1 },
    { kind: 'molar1',    w: 0.158, d: 0.152, h: 0.23, roots: 2 },
    { kind: 'molar2',    w: 0.148, d: 0.145, h: 0.22, roots: 2 }
  ];

  // True U-shaped dental arch curve (Catmull-Rom spline from left 2nd molar around anterior to right 2nd molar)
  const ARCH_CTRL_PTS = [
    new THREE.Vector3(-0.92, 0, -0.58),
    new THREE.Vector3(-0.88, 0, -0.15),
    new THREE.Vector3(-0.78, 0,  0.34),
    new THREE.Vector3(-0.56, 0,  0.76),
    new THREE.Vector3(-0.26, 0,  1.00),
    new THREE.Vector3( 0.00, 0,  1.07),
    new THREE.Vector3( 0.26, 0,  1.00),
    new THREE.Vector3( 0.56, 0,  0.76),
    new THREE.Vector3( 0.78, 0,  0.34),
    new THREE.Vector3( 0.88, 0, -0.15),
    new THREE.Vector3( 0.92, 0, -0.58)
  ];
  const U_ARCH_CURVE = new THREE.CatmullRomCurve3(ARCH_CTRL_PTS, false, 'catmullrom', 0.5);
  const U_ARCH_LEN = U_ARCH_CURVE.getLength();

  // Compute exact arc-length positions for all 14 teeth so adjacent teeth touch with ZERO gaps
  const ARCH_SLOTS = (function () {
    const slots = new Array(14);
    const contactOverlap = 0.008; // slight proximal contact overlap so zero gap is visible
    const midS = 0.5 * U_ARCH_LEN;

    // Right side (i = 7..13) from midline outward
    let sRight = midS;
    for (let i = 7; i < 14; i++) {
      const halfW = TOOTH_SPECS[i].w * 0.96;
      sRight += halfW;
      const u = Math.max(0.02, Math.min(0.98, sRight / U_ARCH_LEN));
      const pt = U_ARCH_CURVE.getPointAt(u);
      const tan = U_ARCH_CURVE.getTangentAt(u);
      slots[i] = { x: pt.x, z: pt.z, rotY: Math.atan2(-tan.z, tan.x), u: u };
      sRight += halfW - contactOverlap;
    }

    // Left side (i = 6..0) from midline outward (mirrored)
    let sLeft = midS;
    for (let i = 6; i >= 0; i--) {
      const halfW = TOOTH_SPECS[i].w * 0.96;
      sLeft -= halfW;
      const u = Math.max(0.02, Math.min(0.98, sLeft / U_ARCH_LEN));
      const pt = U_ARCH_CURVE.getPointAt(u);
      const tan = U_ARCH_CURVE.getTangentAt(u);
      slots[i] = { x: pt.x, z: pt.z, rotY: Math.atan2(-tan.z, tan.x), u: u };
      sLeft -= halfW - contactOverlap;
    }

    return slots;
  })();

  function archZAt(x) {
    // Approximate z on U-arch for legacy callers
    const t = Math.min(1, Math.abs(x) / 0.92);
    return 1.07 - 1.65 * Math.pow(t, 2.2);
  }

  const TARGET = {
    tooth:   { x: ARCH_SLOTS[8].x, y: 0.27, z: ARCH_SLOTS[8].z + 0.09 },
    gum:     { x: ARCH_SLOTS[8].x, y: 0.50, z: ARCH_SLOTS[8].z + 0.11 },
    socket:  { x: ARCH_SLOTS[8].x, y: 0.36, z: ARCH_SLOTS[8].z + 0.06 },
    implant: { x: ARCH_SLOTS[4].x, y: 0.34, z: ARCH_SLOTS[4].z + 0.08 },
    canal:   { x: ARCH_SLOTS[8].x, y: 0.20, z: ARCH_SLOTS[8].z + 0.05 }
  };

  const IDEAL_DIR = [-0.18, -0.22, -0.96];

  const PROCEDURES = {
    anesthesia: {
      title: 'Local Anaesthesia Infiltration',
      subtitle: 'Check → select → inject slowly → aspirate → verify',
      tools: ['syringe', 'explorer', 'mirror'],
      steps: [
        { id: 'check', title: 'Safety check', tool: null, kind: 'ui', uiAction: 'Confirm allergy & history', skipLabel: 'Skip check (unsafe)', instruction: 'Confirm patient identity, allergies, medical history and consent before preparing any syringe.', hint: 'A skipped check is recorded as a missed anaesthesia check.' },
        { id: 'position', title: 'Position the needle', tool: 'syringe', kind: 'click', target: TARGET.gum, tolerance: 0.5, instruction: 'Take the syringe from the carrier and click the highlighted mucobuccal fold above the tooth.', hint: 'The green ring marks the correct injection site.' },
        { id: 'inject', title: 'Deposit slowly', tool: 'syringe', kind: 'hold', target: TARGET.gum, tolerance: 0.42, holdSec: 2.2, instruction: 'Hold the mouse button on the site until the gauge fills. Keep the pointer steady — jerks count as pressure violations.', hint: 'Slow, controlled pressure keeps the patient comfortable.' },
        { id: 'aspirate', title: 'Aspirate', tool: null, requiresTool: 'syringe', kind: 'ui', uiAction: 'Aspirate now', skipLabel: 'Skip aspiration (unsafe)', instruction: 'With the syringe still in hand, aspirate before depositing the remainder.', hint: 'Aspiration checks that the needle is not inside a vessel.' },
        { id: 'verify', title: 'Verify numbness', tool: 'explorer', kind: 'click', target: TARGET.gum, tolerance: 0.55, instruction: 'Change to the explorer and gently tap the injected area to confirm the block worked.', hint: 'Never start treatment before the anaesthetic has taken effect.' }
      ]
    },
    extraction: {
      title: 'Simple Tooth Extraction',
      subtitle: 'Verify → release → grip → luxate → deliver → control bleeding',
      tools: ['scaler', 'forceps', 'gauze', 'mirror'],
      steps: [
        { id: 'verify', title: 'Verify the tooth', tool: null, kind: 'ui', uiAction: 'Verify tooth on radiograph', skipLabel: 'Skip verification (unsafe)', instruction: 'Confirm the correct tooth and review the radiograph before touching the instrument tray.', hint: 'Wrong-site extraction is a never-event.' },
        { id: 'release', title: 'Release the gingiva', tool: 'scaler', kind: 'cycles', reps: 2, target: TARGET.tooth, tolerance: 0.62, instruction: 'Take the scaler and gently separate the gum attachment — move away from and back to the tooth twice.', hint: 'Watch the repetition counter in the side panel.' },
        { id: 'grip', title: 'Seat the forceps', tool: 'forceps', kind: 'click', target: TARGET.tooth, tolerance: 0.42, instruction: 'Grip the crown at the cervical line with the correctly shaped forceps.', hint: 'Do not grip the root or a restoration.' },
        { id: 'luxate', title: 'Luxate gently', tool: 'forceps', kind: 'cycles', reps: 3, target: TARGET.tooth, tolerance: 0.6, instruction: 'Rock the tooth side to side in three slow, controlled cycles.', hint: 'Fast jerks are recorded as pressure violations.' },
        { id: 'deliver', title: 'Deliver the tooth', tool: 'forceps', kind: 'drag', target: TARGET.tooth, tolerance: 0.75, direction: 'up', distance: 0.42, instruction: 'Pull upward along the long axis of the root to deliver the tooth.', hint: 'Pulling sideways is a high-risk attempt.' },
        { id: 'gauze', title: 'Control bleeding', tool: 'gauze', kind: 'hold', target: TARGET.socket, tolerance: 0.6, holdSec: 1.8, instruction: 'Place gauze immediately and hold firm pressure on the socket.', hint: 'Delay here becomes bleeding-control delay in your results.' }
      ]
    },
    implant: {
      title: 'Implant Osteotomy & Placement',
      subtitle: 'Plan → pilot drill → irrigate → place fixture → inspect',
      tools: ['drill', 'irrigator', 'implant', 'mirror'],
      steps: [
        { id: 'plan', title: 'Confirm the plan', tool: null, kind: 'ui', uiAction: 'Mark entry point', skipLabel: 'Skip planning (unsafe)', instruction: 'Confirm implant diameter, length and the planned axis before drilling.', hint: 'The highlighted gap is the osteotomy site.' },
        { id: 'pilot', title: 'Pilot drill', tool: 'drill', kind: 'hold', target: TARGET.implant, tolerance: 0.36, holdSec: 2.3, overdrill: true, instruction: 'Hold on the site until the depth gauge reaches the target — then release immediately.', hint: 'Continuing past the target creates over-drill events.' },
        { id: 'irrigate', title: 'Irrigate', tool: 'irrigator', kind: 'hold', target: TARGET.implant, tolerance: 0.55, holdSec: 1.2, instruction: 'Cool and clean the osteotomy with irrigation.', hint: 'Heat and debris prevent osseointegration.' },
        { id: 'place', title: 'Seat the implant', tool: 'implant', kind: 'hold', target: TARGET.implant, tolerance: 0.45, holdSec: 2.0, instruction: 'Rotate the fixture into the osteotomy to the planned depth.', hint: 'Stay coaxial with the planned axis.' },
        { id: 'inspect', title: 'Final inspection', tool: 'mirror', kind: 'click', target: TARGET.implant, tolerance: 0.75, instruction: 'Inspect the site with the mouth mirror and complete the procedure.', hint: 'Confirm the fixture is stable and the site is clean.' }
      ]
    },
    rootcanal: {
      title: 'Root Canal Treatment — Start to Finish',
      subtitle: 'Isolate → access → locate → shape → irrigate → obturate → verify',
      tools: ['drill', 'explorer', 'file', 'irrigator', 'gutta', 'mirror'],
      steps: [
        { id: 'dam', title: 'Isolate the tooth', tool: null, kind: 'ui', uiAction: 'Place rubber dam', skipLabel: 'Skip isolation (unsafe)', instruction: 'Isolate the tooth with a rubber dam and confirm the field is dry.', hint: 'Saliva contamination compromises the whole treatment.' },
        { id: 'access', title: 'Access cavity', tool: 'drill', kind: 'hold', target: TARGET.canal, tolerance: 0.38, holdSec: 2.1, overdrill: true, instruction: 'Remove the chamber roof. Release as soon as the depth gauge reaches target.', hint: 'Over-drilling here can perforate the tooth.' },
        { id: 'locate', title: 'Locate canals', tool: 'explorer', kind: 'click', target: TARGET.canal, tolerance: 0.5, instruction: 'Explore the chamber floor and locate the canal orifices.', hint: 'Missed canals are the most common cause of retreatment.' },
        { id: 'shape', title: 'Shape & clean', tool: 'file', kind: 'cycles', reps: 3, target: TARGET.canal, tolerance: 0.55, instruction: 'Use the endo file in three gentle in-and-out cycles.', hint: 'Never force a file against resistance.' },
        { id: 'irrigate', title: 'Irrigate', tool: 'irrigator', kind: 'hold', target: TARGET.canal, tolerance: 0.55, holdSec: 1.5, instruction: 'Irrigate thoroughly to disinfect and flush debris.', hint: 'Cleaning, not just shaping, removes bacteria.' },
        { id: 'obturate', title: 'Obturate', tool: 'gutta', kind: 'hold', target: TARGET.canal, tolerance: 0.45, holdSec: 1.8, instruction: 'Condense gutta-percha to the working length.', hint: 'A dense fill prevents re-infection.' },
        { id: 'final', title: 'Verify restoration', tool: 'mirror', kind: 'click', target: TARGET.canal, tolerance: 0.75, instruction: 'Check the final restoration with the mirror and finish the case.', hint: 'A coronal seal protects the treatment.' }
      ]
    }
  };

  // ---------------------------------------------------------------------------
  // Procedural Anatomical Dental Geometry Builders
  // ---------------------------------------------------------------------------

  function createAnatomicalCrown(spec, isUpper) {
    // High-res sphere deformed into anatomical tooth crown with vertex-colored enamel & fissures
    const geo = new THREE.SphereGeometry(1, 28, 22);
    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);

    const colCervical = new THREE.Color('#dfd0b0'); // warm dentin-tinted cervical third
    const colBody = new THREE.Color('#f4f0e6');     // natural pearly enamel
    const colIncisal = new THREE.Color('#eef4f7');  // slightly translucent cool edge
    const colFissure = new THREE.Color('#b89f7d');  // subtle occlusal groove shading
    const tmpCol = new THREE.Color();

    const kind = spec.kind;
    for (let idx = 0; idx < pos.count; idx++) {
      let x = pos.getX(idx); // mesio-distal (-1..1)
      let y = pos.getY(idx); // cervical (-1) to occlusal/incisal (+1)
      let z = pos.getZ(idx); // lingual (-1) to buccal/labial (+1)

      // Normalized height t in [0, 1] from cervical base (-1) to occlusal tip (+1)
      const t = (y + 1) * 0.5;

      // Cervical constriction (CEJ) near bottom, slight cervical bulge at t ~ 0.22
      const cejTaper = t < 0.25 ? 0.72 + 0.28 * Math.sin((t / 0.25) * (Math.PI / 2)) : 1.0;
      const heightBulge = 1.0 + 0.08 * Math.sin(t * Math.PI);

      // Squarish/rounded-rect cross section for posterior teeth, oval/chisel for anterior
      const r2 = x * x + z * z;
      if (kind === 'molar1' || kind === 'molar2') {
        const sq = 1.0 + 0.14 * (x * x * z * z);
        x *= sq;
        z *= sq;
        // Slight occlusal table flattening + 4/5 cusp sculpting
        if (t > 0.55) {
          const oc = (t - 0.55) / 0.45;
          // 4 cusps at quadrants (+/-0.46, +/-0.44)
          const cMB = Math.exp(-((x + 0.46) ** 2 + (z - 0.44) ** 2) * 5.2);
          const cDB = Math.exp(-((x - 0.46) ** 2 + (z - 0.44) ** 2) * 5.2);
          const cML = Math.exp(-((x + 0.44) ** 2 + (z + 0.44) ** 2) * 5.2);
          const cDL = Math.exp(-((x - 0.44) ** 2 + (z + 0.44) ** 2) * 5.2);
          const fifth = kind === 'molar1' ? 0.16 * Math.exp(-((x - 0.05) ** 2 + (z - 0.52) ** 2) * 8.0) : 0;
          const cuspHeight = 0.24 * (cMB + cDB + cML + cDL) + fifth;
          // Central fossa & cross-fissure depression
          const fossa = 0.18 * Math.exp(-(x * x + z * z) * 4.5);
          const grooveX = 0.08 * Math.exp(-z * z * 18.0) * Math.exp(-x * x * 1.4);
          const grooveZ = 0.07 * Math.exp(-x * x * 18.0) * Math.exp(-z * z * 1.4);
          y = 0.10 + oc * 0.72 + oc * (cuspHeight - fossa - grooveX - grooveZ);
        }
      } else if (kind === 'premolar1' || kind === 'premolar2') {
        const sq = 1.0 + 0.08 * (x * x * z * z);
        x *= sq;
        z *= sq;
        if (t > 0.52) {
          const oc = (t - 0.52) / 0.48;
          const buccalCusp = 0.30 * Math.exp(-(x * x * 3.8 + (z - 0.44) ** 2 * 6.0));
          const lingualScale = kind === 'premolar1' ? 0.18 : 0.24;
          const lingualCusp = lingualScale * Math.exp(-(x * x * 3.8 + (z + 0.42) ** 2 * 6.0));
          const centralGroove = 0.14 * Math.exp(-z * z * 14.0) * Math.exp(-x * x * 2.0);
          y = 0.08 + oc * 0.72 + oc * (buccalCusp + lingualCusp - centralGroove);
        }
      } else if (kind === 'canine') {
        // Natural rounded canine cusp + lingual cingulum
        if (t > 0.35) {
          const ct = (t - 0.35) / 0.65;
          z *= 1.0 - 0.58 * ct;
          z += 0.12 * ct;
          x *= 1.0 - 0.32 * ct * ct;
          const peak = 0.10 * Math.exp(-(x * x * 4.0));
          y += ct * peak;
        }
        // Subtle lingual fossa
        if (z < -0.1 && t > 0.35 && t < 0.85) {
          z += 0.10 * Math.exp(-x * x * 3.0);
        }
      } else {
        // Central & lateral incisors: chisel-like incisal edge, convex labial, concave lingual fossa
        if (t > 0.28) {
          const it = (t - 0.28) / 0.72;
          z *= 1.0 - 0.72 * Math.pow(it, 1.15);
          z += 0.16 * it; // slight labial tilt of incisal edge
          // Broaden mesio-distally near incisal edge
          x *= 0.88 + 0.16 * it;
          // Flatten incisal edge slightly
          if (y > 0.78) y = 0.78 + (y - 0.78) * 0.35;
        }
        if (z < -0.05 && t > 0.32 && t < 0.88) {
          z += 0.13 * Math.exp(-x * x * 2.5) * Math.sin(((t - 0.32) / 0.56) * Math.PI);
        }
      }

      x *= spec.w * cejTaper * heightBulge;
      z *= spec.d * cejTaper * heightBulge;
      y = (y + 1) * 0.5 * spec.h; // base at y = 0, tip at y = spec.h

      // Vertex color blending
      if (t < 0.32) {
        tmpCol.copy(colCervical).lerp(colBody, t / 0.32);
      } else if (t < 0.78) {
        tmpCol.copy(colBody);
      } else {
        tmpCol.copy(colBody).lerp(colIncisal, (t - 0.78) / 0.22);
      }
      // Occlusal fissure tinting for molars/premolars
      if ((kind === 'molar1' || kind === 'molar2' || kind === 'premolar1' || kind === 'premolar2') && t > 0.72) {
        const nx = x / spec.w;
        const nz = z / spec.d;
        const grooveMask = Math.max(
          Math.exp(-nz * nz * 14.0) * Math.exp(-nx * nx * 2.2),
          (kind === 'molar1' || kind === 'molar2') ? Math.exp(-nx * nx * 14.0) * Math.exp(-nz * nz * 2.2) : 0
        );
        tmpCol.lerp(colFissure, Math.min(0.65, grooveMask * 0.6));
      }

      if (isUpper) {
        // Upper jaw crowns point DOWN (-y) into the mouth opening
        y = -y;
      }

      pos.setXYZ(idx, x, y, z);
      colors[idx * 3] = tmpCol.r;
      colors[idx * 3 + 1] = tmpCol.g;
      colors[idx * 3 + 2] = tmpCol.b;
    }

    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    return geo;
  }

  function createAnatomicalRoot(spec, isUpper, rootMat) {
    const rootGroup = new THREE.Group();
    const rootLen = spec.kind === 'canine' ? 0.20 : 0.18;
    // Roots go INTO the bone/gum: UP (+y) for upper jaw, DOWN (-y) for lower jaw
    const dir = isUpper ? 1 : -1;

    if (spec.roots === 2) {
      for (const side of [-1, 1]) {
        const rGeo = new THREE.ConeGeometry(spec.w * 0.32, rootLen, 10);
        const rMesh = new THREE.Mesh(rGeo, rootMat);
        rMesh.position.set(side * spec.w * 0.30, dir * rootLen * 0.48, 0);
        rMesh.rotation.z = isUpper ? -side * 0.12 : Math.PI + side * 0.12;
        rootGroup.add(rMesh);
      }
    } else {
      const rGeo = new THREE.ConeGeometry(spec.w * 0.50, rootLen, 12);
      const rMesh = new THREE.Mesh(rGeo, rootMat);
      rMesh.scale.set(1, 1, spec.d / spec.w);
      rMesh.position.set(0, dir * rootLen * 0.48, 0);
      rMesh.rotation.z = isUpper ? 0 : Math.PI;
      rootGroup.add(rMesh);
    }
    return rootGroup;
  }

  function createSculptedGum(isUpper, toothSlots) {
    const yBase = isUpper ? 0.50 : -0.50;
    const radialSegs = 24;
    const tubularSegs = 112;

    // Extend the U-arch slightly past the 2nd molars for retromolar pad / tuberosity
    const gumPts = [
      new THREE.Vector3(-0.94, yBase, -0.78),
      ...ARCH_CTRL_PTS.map((p) => new THREE.Vector3(p.x, yBase, p.z)),
      new THREE.Vector3(0.94, yBase, -0.78)
    ];
    const curve = new THREE.CatmullRomCurve3(gumPts, false, 'catmullrom', 0.5);
    const gumRadius = 0.118;
    const geo = new THREE.TubeGeometry(curve, tubularSegs, gumRadius, radialSegs, false);
    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);

    // Coral-pink gum palette matching the reference 3D jaw model
    const colMucosa   = new THREE.Color(isUpper ? '#c85858' : '#c25454');
    const colAttached = new THREE.Color(isUpper ? '#df7573' : '#d96e6c');
    const colMargin   = new THREE.Color(isUpper ? '#ee9a96' : '#ea938f');
    const tmpCol = new THREE.Color();

    for (let i = 0; i < pos.count; i++) {
      let x = pos.getX(i);
      let y = pos.getY(i);
      let z = pos.getZ(i);

      // Compute scalloped interdental papillae wave along tooth slots
      let papilla = 0;
      for (let t = 0; t < toothSlots.length; t++) {
        const dx = x - toothSlots[t].x;
        const dz = z - toothSlots[t].z;
        papilla -= Math.exp(-(dx * dx + dz * dz) / 0.011);
      }

      const dy = y - yBase;
      const towardCrown = isUpper ? dy < 0 : dy > 0;
      const crownFactor = Math.max(0, Math.min(1, (isUpper ? -dy : dy) / gumRadius));
      const baseFactor  = Math.max(0, Math.min(1, (isUpper ? dy : -dy) / gumRadius));

      if (towardCrown) {
        // Scalloped gingival margin hugging every tooth neck
        y += (isUpper ? 1 : -1) * papilla * 0.024 * crownFactor;
        y += (isUpper ? 1 : -1) * 0.015 * crownFactor;
      } else {
        // Rounded alveolar ridge / mandibular base
        y += (isUpper ? 0.04 : -0.05) * baseFactor;
      }

      if (crownFactor > 0.6) {
        tmpCol.copy(colAttached).lerp(colMargin, (crownFactor - 0.6) / 0.4);
      } else {
        tmpCol.copy(colMucosa).lerp(colAttached, crownFactor / 0.6);
      }

      pos.setXYZ(i, x, y, z);
      colors[i * 3]     = tmpCol.r;
      colors[i * 3 + 1] = tmpCol.g;
      colors[i * 3 + 2] = tmpCol.b;
    }

    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    const mat = new THREE.MeshPhysicalMaterial({
      vertexColors: true,
      roughness: 0.36,
      metalness: 0.0,
      clearcoat: 0.68,
      clearcoatRoughness: 0.24
    });
    return new THREE.Mesh(geo, mat);
  }

  function createTongueMesh() {
    const geo = new THREE.SphereGeometry(1, 36, 26);
    const pos = geo.attributes.position;
    const colors = new Float32Array(pos.count * 3);
    const colTip   = new THREE.Color('#e36f71');
    const colBody  = new THREE.Color('#cf585c');
    const colSulcus = new THREE.Color('#b64348');
    const tmpCol = new THREE.Color();

    for (let i = 0; i < pos.count; i++) {
      let x = pos.getX(i);
      let y = pos.getY(i);
      let z = pos.getZ(i);

      // Taper toward the anterior tip (z > 0)
      const zNorm = (z + 1) * 0.5; // 0 at back, 1 at tip
      const widthTaper = 1.0 - 0.38 * Math.pow(Math.max(0, z), 1.6);
      x *= widthTaper;

      // Flatten bottom, dome top with median longitudinal sulcus (groove)
      if (y < 0) y *= 0.45;
      if (y > 0) {
        const sulcus = 0.22 * Math.exp(-(x * x) * 16.0) * Math.exp(-Math.pow(z - 0.1, 2) * 1.4);
        y = y * 0.92 - sulcus;
      }

      const sulcusBlend = Math.exp(-(x * x) * 14.0) * (y > 0 ? 1 : 0);
      tmpCol.copy(colBody).lerp(colTip, Math.max(0, z) * 0.65);
      tmpCol.lerp(colSulcus, sulcusBlend * 0.55);

      pos.setXYZ(i, x * 0.66, y * 0.26, z * 0.88);
      colors[i * 3]     = tmpCol.r;
      colors[i * 3 + 1] = tmpCol.g;
      colors[i * 3 + 2] = tmpCol.b;
    }

    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    return new THREE.Mesh(
      geo,
      new THREE.MeshPhysicalMaterial({
        vertexColors: true,
        roughness: 0.42,
        clearcoat: 0.62,
        clearcoatRoughness: 0.26
      })
    );
  }

  function v3(point) { return new THREE.Vector3(point.x, point.y, point.z); }
  function clamp(value, min, max) { return Math.max(min, Math.min(max, value)); }

  function toolColour(id) {
    const t = TOOLS.find((x) => x.id === id);
    return t ? t.colour : '#cbd5dc';
  }

  function buildToolModel(id) {
    const group = new THREE.Group();
    const metal = new THREE.MeshStandardMaterial({ color: toolColour(id), metalness: 0.65, roughness: 0.32 });
    const dark = new THREE.MeshStandardMaterial({ color: '#31424d', metalness: 0.4, roughness: 0.5 });
    const primary = new THREE.MeshStandardMaterial({ color: toolColour(id), metalness: 0.3, roughness: 0.45 });

    function cylinder(radius, length, material, z, radiusTop) {
      const geo = new THREE.CylinderGeometry(radiusTop == null ? radius : radiusTop, radius, length, 12);
      const mesh = new THREE.Mesh(geo, material);
      mesh.rotation.x = Math.PI / 2;
      mesh.position.z = z;
      group.add(mesh);
      return mesh;
    }
    function box(w, h, d, material, x, y, z, rz) {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
      mesh.position.set(x, y, z);
      if (rz) mesh.rotation.z = rz;
      group.add(mesh);
      return mesh;
    }

    cylinder(0.035, 0.55, metal, 0.12);
    switch (id) {
      case 'mirror':
        cylinder(0.02, 0.1, dark, -0.18);
        { const m = new THREE.Mesh(new THREE.CircleGeometry(0.13, 24), new THREE.MeshStandardMaterial({ color: '#dcecf2', metalness: 0.9, roughness: 0.15 })); m.position.z = -0.25; group.add(m); }
        break;
      case 'explorer':
        cylinder(0.012, 0.16, metal, -0.19);
        { const tip = new THREE.Mesh(new THREE.ConeGeometry(0.018, 0.14, 8), metal); tip.rotation.x = -Math.PI / 2.4; tip.position.set(0.03, 0.02, -0.33); group.add(tip); }
        break;
      case 'syringe':
        cylinder(0.055, 0.3, primary, -0.1);
        cylinder(0.012, 0.34, new THREE.MeshStandardMaterial({ color: '#dce8ec', metalness: 0.8 }), -0.42);
        box(0.11, 0.09, 0.03, dark, 0, 0.07, -0.02);
        box(0.015, 0.16, 0.02, metal, 0, 0.12, 0.16);
        break;
      case 'scaler':
        cylinder(0.014, 0.16, metal, -0.2);
        { const tip = new THREE.Mesh(new THREE.ConeGeometry(0.02, 0.16, 8), metal); tip.rotation.x = -Math.PI / 2.6; tip.position.set(0.04, 0.01, -0.34); group.add(tip); }
        break;
      case 'forceps':
        cylinder(0.05, 0.2, primary, 0.16);
        box(0.035, 0.13, 0.5, metal, -0.07, 0, -0.2, -0.12);
        box(0.035, 0.13, 0.5, metal, 0.07, 0, -0.2, 0.12);
        break;
      case 'gauze':
        box(0.28, 0.03, 0.3, new THREE.MeshStandardMaterial({ color: '#f5f0e4', roughness: 0.95 }), 0, 0, -0.2);
        break;
      case 'drill':
        cylinder(0.08, 0.34, primary, 0.06);
        cylinder(0.04, 0.22, metal, -0.21);
        { const tip = new THREE.Mesh(new THREE.ConeGeometry(0.035, 0.16, 10), metal); tip.rotation.x = -Math.PI / 2; tip.position.z = -0.39; group.add(tip); }
        break;
      case 'irrigator':
        cylinder(0.05, 0.3, new THREE.MeshStandardMaterial({ color: '#78b9f2', roughness: 0.35 }), -0.1);
        cylinder(0.008, 0.33, metal, -0.4);
        break;
      case 'implant':
        cylinder(0.06, 0.25, primary, 0.02);
        cylinder(0.045, 0.32, new THREE.MeshStandardMaterial({ color: '#d6b56d', metalness: 0.8 }), -0.28, 0.03);
        break;
      case 'file':
        cylinder(0.008, 0.18, metal, -0.2);
        cylinder(0.012, 0.28, new THREE.MeshStandardMaterial({ color: '#e6a5b5', metalness: 0.6 }), -0.42);
        break;
      case 'gutta':
        cylinder(0.018, 0.46, new THREE.MeshStandardMaterial({ color: '#e8764b', roughness: 0.6 }), -0.24);
        cylinder(0.04, 0.08, metal, 0.02);
        break;
      default:
        cylinder(0.025, 0.2, metal, -0.2);
    }
    return group;
  }

  class Simulation {
    constructor(options) {
      this.mount = options.mount;
      this.procedureId = options.procedureId;
      this.def = PROCEDURES[options.procedureId];
      this.onComplete = options.onComplete || function () {};
      this.onExit = options.onExit || function () {};
      this.ac = new AbortController();
      this.running = true;
      this.finished = false;
      this.clockStart = performance.now();
      this.lastFrame = this.clockStart;
      this.lastActionAt = this.clockStart;
      this.pointerNDC = new THREE.Vector2(0, 0);
      this.pointerClient = { x: 0, y: 0 };
      this.pointerWorld = new THREE.Vector3();
      this.lastPointerWorld = null;
      this.toolDir = new THREE.Vector3(0, 0, -1);
      this.radius = 3.85;
      this.theta = 0.34;
      this.phi = 1.32;
      this.viewTarget = new THREE.Vector3(0, -0.05, 0.12);
      this.desiredTarget = this.viewTarget.clone();
      this.desiredRadius = this.radius;
      this.mouthOpen = true;
      this.jawAngle = 0.46;
      this.targetJawAngle = 0.46;
      this.equipped = null;
      this.orbiting = false;
      this.acting = false;
      this.progress = 0;
      this.overdrillTimer = 0;
      this.deviationSamples = [];
      this.allDeviationSamples = [];
      this.cycleOut = false;
      this.dragStart = null;
      this.wrongDirectionFlagged = false;
      this.stepIndex = 0;
      this.stepStartAt = this.clockStart;
      this.hesitationRecorded = false;
      this.reps = 0;
      this.lastWarningRender = 0;
      this.warnings = [];
      this.metrics = {
        picks: 0, correctPicks: 0, toolChanges: 0, overdrill: 0, pressure: 0,
        missedCheck: 0, bleedingDelay: 0, hesitation: 0, highRisk: 0,
        extractionAt: null, lastPressureAt: 0
      };
      this.stepLog = [];

      this._buildDOM();
      this._initScene();
      this._bindEvents();
      this._startStep(0);
      this._renderSteps();
      this._renderTray();
      this._loop();
    }

    _buildDOM() {
      const def = this.def;
      this.mount.innerHTML =
        '<div class="sim-shell">' +
          '<div class="sim-header">' +
            '<div><div class="sim-eyebrow">SIMULATION LAB</div><h2>' + this.esc(def.title) + '</h2><p>' + this.esc(def.subtitle) + '</p></div>' +
            '<div class="sim-header-right"><button class="btn jaw-btn" id="sim-jaw-toggle">👄 Close mouth</button><div class="sim-timer">⏱ <span id="sim-time">00:00</span></div><button class="btn primary" id="sim-finish">End &amp; evaluate</button><button class="btn ghost" id="sim-exit">Exit lab</button></div>' +
          '</div>' +
          '<div class="sim-grid">' +
            '<aside class="sim-panel sim-carrier">' +
              '<h3>Tool carrier</h3><p class="panel-note">Drag a tool onto the mouth, or click to pick it up.</p>' +
              '<div id="sim-tools" class="tool-list"></div>' +
              '<button class="btn subtle wide" id="sim-return">↩ Return tool to carrier</button>' +
              '<h3 class="mt">Camera</h3>' +
              '<div class="view-buttons"><button data-view="face" class="view-btn active">Face</button><button data-view="gums" class="view-btn">Gums</button><button data-view="tooth" class="view-btn">Tooth</button></div>' +
              '<p class="panel-note">Drag on the mouth to rotate · scroll to zoom · right-drag rotates while a tool is held.</p>' +
            '</aside>' +
            '<section class="sim-stage">' +
              '<div id="sim-canvas-wrap" class="canvas-wrap"><canvas id="sim-canvas"></canvas>' +
                '<div class="stage-top"><span id="sim-step-pill" class="step-pill"></span><span id="sim-align" class="align-pill">Alignment: —</span></div>' +
                '<div class="stage-bottom"><div id="sim-gauge-wrap" class="gauge-wrap hidden"><div class="gauge-label"><span id="sim-gauge-label">Depth</span><span id="sim-gauge-value">0%</span></div><div class="gauge"><div id="sim-gauge-fill" class="gauge-fill"></div><div class="gauge-target"></div></div></div>' +
                '<div id="sim-deviation" class="deviation-pill">Tip deviation: 0.00 mm</div></div>' +
              '</div>' +
            '</section>' +
            '<aside class="sim-panel sim-guide">' +
              '<h3>Procedure steps</h3>' +
              '<div class="step-instruction"><p id="sim-instruction"></p><small id="sim-hint"></small></div>' +
              '<div id="sim-steps" class="step-list"></div>' +
              '<div id="sim-ui-action" class="ui-action"></div>' +
              '<h3 class="mt">Safety feed</h3><div id="sim-warnings" class="warning-feed"><div class="feed-empty">No warnings. Good practice.</div></div>' +
              '<div class="live-metrics"><div><span>Picks correct</span><strong id="sim-accuracy">—</strong></div><div><span>Pressure events</span><strong id="sim-pressure">0</strong></div><div><span>Tool changes</span><strong id="sim-changes">0</strong></div></div>' +
            '</aside>' +
          '</div>' +
        '</div>';
      this.canvas = this.mount.querySelector('#sim-canvas');
      this.wrap = this.mount.querySelector('#sim-canvas-wrap');
    }

    esc(value) { return String(value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

    _initScene() {
      if (!THREE) throw new Error('Three.js failed to load.');
      this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: true, alpha: false });
      this.renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
      this.renderer.outputColorSpace = THREE.SRGBColorSpace;
      this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
      this.renderer.toneMappingExposure = 1.08;
      this.scene = new THREE.Scene();
      this.scene.background = new THREE.Color('#eff3f6');
      this.scene.fog = new THREE.Fog('#eff3f6', 10, 20);
      this.camera = new THREE.PerspectiveCamera(44, 1, 0.1, 100);

      this.scene.add(new THREE.AmbientLight(0xffffff, 0.72));
      const hemi = new THREE.HemisphereLight(0xffffff, 0xd8e2e8, 0.85);
      this.scene.add(hemi);
      const key = new THREE.DirectionalLight(0xfffdf9, 1.45);
      key.position.set(2.5, 4.8, 5.5);
      this.scene.add(key);
      const rim = new THREE.DirectionalLight(0xeef6ff, 0.85);
      rim.position.set(-2.8, 2.2, -3.5);
      this.scene.add(rim);
      const fill = new THREE.PointLight(0xfff5ee, 0.65);
      fill.position.set(-2.5, 0.5, 3.6);
      this.scene.add(fill);

      this.oral = new THREE.Group();
      this.scene.add(this.oral);
      this._buildMouth();
      this._buildFace();

      this.targetRing = new THREE.Mesh(
        new THREE.TorusGeometry(0.18, 0.02, 10, 32),
        new THREE.MeshBasicMaterial({ color: 0x39d98a, transparent: true, opacity: 0.95, depthTest: false })
      );
      this.targetRing.renderOrder = 10;
      this.scene.add(this.targetRing);
      this.targetCore = new THREE.Mesh(
        new THREE.SphereGeometry(0.035, 12, 8),
        new THREE.MeshBasicMaterial({ color: 0x9dffcf, depthTest: false })
      );
      this.targetCore.renderOrder = 11;
      this.scene.add(this.targetCore);

      const guideGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
      this.guideLine = new THREE.Line(guideGeo, new THREE.LineBasicMaterial({ color: 0x6be7c4, transparent: true, opacity: 0.5 }));
      this.scene.add(this.guideLine);

      this.toolGroup = new THREE.Group();
      this.scene.add(this.toolGroup);
      this._resize();
      this.observer = new ResizeObserver(() => this._resize());
      this.observer.observe(this.wrap);
    }

    _archZ(x) { return 0.9 - 0.35 * x * x; }

    _buildMouth() {
      const enamel = new THREE.MeshPhysicalMaterial({
        vertexColors: true,
        roughness: 0.14,
        metalness: 0.01,
        clearcoat: 0.90,
        clearcoatRoughness: 0.10,
        ior: 1.55
      });

      this.upperJaw = new THREE.Group();
      this.oral.add(this.upperJaw);

      // TMJ hinge pivot at posterior condyle position
      this.jawPivot = new THREE.Group();
      this.jawPivot.position.set(0, 0.22, -0.96);
      this.jawPivot.rotation.x = this.jawAngle;
      this.oral.add(this.jawPivot);

      this.lowerJaw = new THREE.Group();
      this.lowerJaw.position.set(0, -0.22, 0.96);
      this.jawPivot.add(this.lowerJaw);

      // Build upper and lower U-shaped gums + all 14 teeth per arch with zero gaps
      for (const arch of [1, -1]) {
        const isUpper = arch === 1;
        const yBase = isUpper ? 0.50 : -0.50;
        const targetGroup = isUpper ? this.upperJaw : this.lowerJaw;

        const gum = createSculptedGum(isUpper, ARCH_SLOTS);
        targetGroup.add(gum);

        for (let i = 0; i < 14; i++) {
          const slot = ARCH_SLOTS[i];
          const spec = TOOTH_SPECS[i];
          const tooth = new THREE.Group();
          tooth.position.set(slot.x, yBase, slot.z);
          tooth.rotation.y = slot.rotY;

          const crownGeo = createAnatomicalCrown(spec, isUpper);
          const crown = new THREE.Mesh(crownGeo, enamel);
          // Seat cervical neck cleanly inside the scalloped gum margin
          crown.position.y = isUpper ? -0.07 : 0.07;
          tooth.add(crown);

          if (isUpper && i === 8) {
            crown.material = enamel.clone();
            crown.material.emissive = new THREE.Color(0x134e4a);
            crown.material.emissiveIntensity = 0.22;
            this.heroTooth = tooth;
            this.heroBasePos = tooth.position.clone();
          }
          targetGroup.add(tooth);
        }
      }

      // Hard palate (roof of upper jaw)
      const palate = new THREE.Mesh(
        new THREE.SphereGeometry(1.0, 32, 20),
        new THREE.MeshPhysicalMaterial({
          color: 0xc95a5c,
          roughness: 0.45,
          clearcoat: 0.55,
          side: THREE.DoubleSide
        })
      );
      palate.scale.set(0.86, 0.26, 0.96);
      palate.position.set(0, 0.54, 0.08);
      this.upperJaw.add(palate);

      // Posterior oral wall / pharynx connecting upper and lower arches cleanly
      const throat = new THREE.Mesh(
        new THREE.CylinderGeometry(0.92, 0.88, 0.88, 24, 1, true, Math.PI * 0.65, Math.PI * 0.70),
        new THREE.MeshPhysicalMaterial({
          color: 0xb64b4e,
          roughness: 0.52,
          clearcoat: 0.45,
          side: THREE.DoubleSide
        })
      );
      throat.position.set(0, 0.10, -0.25);
      this.upperJaw.add(throat);

      // Sculpted tongue with central sulcus attached to lower jaw
      const tongue = createTongueMesh();
      tongue.position.set(0, -0.34, 0.08);
      this.lowerJaw.add(tongue);

      // Interactive procedure FX meshes (socket/cavity, implant fixture, gauze, gutta-percha, spray)
      this.fxGroup = new THREE.Group();
      this.oral.add(this.fxGroup);

      this.cavityMesh = new THREE.Mesh(
        new THREE.CylinderGeometry(0.085, 0.06, 0.12, 16),
        new THREE.MeshStandardMaterial({ color: 0x2b1218, roughness: 0.9 })
      );
      this.cavityMesh.visible = false;
      this.fxGroup.add(this.cavityMesh);

      this.implantMesh = new THREE.Mesh(
        new THREE.CylinderGeometry(0.068, 0.048, 0.28, 16),
        new THREE.MeshStandardMaterial({ color: 0xd6b56d, metalness: 0.85, roughness: 0.25 })
      );
      this.implantMesh.position.set(TARGET.implant.x, TARGET.implant.y, TARGET.implant.z);
      this.implantMesh.visible = false;
      this.fxGroup.add(this.implantMesh);

      this.gauzeMesh = new THREE.Mesh(
        new THREE.BoxGeometry(0.28, 0.10, 0.28),
        new THREE.MeshStandardMaterial({ color: 0xf6efe2, roughness: 0.95 })
      );
      this.gauzeMesh.position.set(TARGET.socket.x, TARGET.socket.y - 0.05, TARGET.socket.z);
      this.gauzeMesh.visible = false;
      this.fxGroup.add(this.gauzeMesh);

      this.guttaMesh = new THREE.Mesh(
        new THREE.ConeGeometry(0.032, 0.18, 10),
        new THREE.MeshStandardMaterial({ color: 0xe8764b, roughness: 0.5 })
      );
      this.guttaMesh.position.set(TARGET.canal.x, TARGET.canal.y + 0.05, TARGET.canal.z);
      this.guttaMesh.visible = false;
      this.fxGroup.add(this.guttaMesh);

      this.sprayGroup = new THREE.Group();
      for (let p = 0; p < 10; p++) {
        const drop = new THREE.Mesh(
          new THREE.SphereGeometry(0.015, 6, 6),
          new THREE.MeshBasicMaterial({ color: 0x8be2ff, transparent: true, opacity: 0.75 })
        );
        this.sprayGroup.add(drop);
      }
      this.sprayGroup.visible = false;
      this.fxGroup.add(this.sprayGroup);

      const tray = new THREE.Mesh(
        new THREE.BoxGeometry(2.4, 0.08, 0.55),
        new THREE.MeshStandardMaterial({ color: 0x344d59, metalness: 0.3, roughness: 0.55 })
      );
      tray.position.set(0, -1.65, 0.85);
      this.oral.add(tray);
      this.trayItems = {};
      PROCEDURES[this.procedureId].tools.forEach((id, i) => {
        const item = new THREE.Mesh(
          new THREE.CylinderGeometry(0.032, 0.032, 0.34, 10),
          new THREE.MeshStandardMaterial({ color: toolColour(id), metalness: 0.5, roughness: 0.4 })
        );
        item.rotation.z = Math.PI / 2;
        item.position.set(-0.85 + i * 0.33, -1.56, 0.85);
        item.userData.toolId = id;
        this.oral.add(item);
        this.trayItems[id] = item;
      });
    }

    _buildFace() {
      this.face = new THREE.Group();
      this.scene.add(this.face);
    }

    _bindEvents() {
      const signal = this.ac.signal;
      this.mount.querySelector('#sim-exit').addEventListener('click', () => this.onExit(), { signal });
      this.mount.querySelector('#sim-finish').addEventListener('click', () => this._finish(), { signal });
      this.mount.querySelector('#sim-return').addEventListener('click', () => this._unequip(true), { signal });
      const jawBtn = this.mount.querySelector('#sim-jaw-toggle');
      if (jawBtn) {
        jawBtn.addEventListener('click', () => {
          this.mouthOpen = !this.mouthOpen;
          this.targetJawAngle = this.mouthOpen ? 0.56 : 0.02;
          jawBtn.textContent = this.mouthOpen ? '👄 Close mouth' : '👄 Open mouth';
          this.lastActionAt = performance.now();
        }, { signal });
      }
      this.mount.querySelectorAll('.view-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
          this.mount.querySelectorAll('.view-btn').forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          this._setView(btn.dataset.view);
          this.lastActionAt = performance.now();
        }, { signal });
      });
      this.mount.querySelector('#sim-tools').addEventListener('click', (e) => {
        const card = e.target.closest('[data-tool]');
        if (card) this._equip(card.dataset.tool);
      }, { signal });
      this.mount.querySelector('#sim-tools').addEventListener('dragstart', (e) => {
        const card = e.target.closest('[data-tool]');
        if (card && e.dataTransfer) e.dataTransfer.setData('text/plain', card.dataset.tool);
      }, { signal });
      this.canvas.addEventListener('dragover', (e) => e.preventDefault(), { signal });
      this.canvas.addEventListener('drop', (e) => {
        e.preventDefault();
        const id = e.dataTransfer && e.dataTransfer.getData('text/plain');
        if (id) this._equip(id);
      }, { signal });
      this.mount.querySelector('#sim-ui-action').addEventListener('click', (e) => {
        const btn = e.target.closest('[data-ui]');
        if (!btn) return;
        this.lastActionAt = performance.now();
        if (btn.dataset.ui === 'skip') {
          if (this.procedureId === 'anesthesia') this.metrics.missedCheck += 1;
          else this.metrics.highRisk += 1;
          this._raiseWarning('Safety step skipped — recorded in your performance.', 'danger');
        }
        this._completeStep();
      }, { signal });
      this.mount.querySelector('#sim-warnings').addEventListener('click', (e) => {
        const btn = e.target.closest('[data-ack]');
        if (!btn) return;
        const w = this.warnings.find((x) => x.id === btn.dataset.ack);
        if (w) { w.acked = true; w.acknowledgedAt = performance.now(); this._renderWarnings(); }
      }, { signal });

      this.canvas.addEventListener('contextmenu', (e) => e.preventDefault(), { signal });
      this.canvas.addEventListener('pointerdown', (e) => this._pointerDown(e), { signal });
      global.addEventListener('pointermove', (e) => this._pointerMove(e), { signal });
      global.addEventListener('pointerup', (e) => this._pointerUp(e), { signal });
      this.canvas.addEventListener('wheel', (e) => {
        e.preventDefault();
        this.desiredRadius = clamp(this.desiredRadius * (1 + e.deltaY * 0.0011), 1.1, 10);
      }, { signal, passive: false });
    }

    _resize() {
      if (!this.renderer || !this.wrap) return;
      const w = Math.max(320, this.wrap.clientWidth);
      const h = Math.max(320, this.wrap.clientHeight);
      this.renderer.setSize(w, h, false);
      this.camera.aspect = w / h;
      this.camera.updateProjectionMatrix();
    }

    get step() { return this.def.steps[this.stepIndex]; }

    _setView(mode) {
      if (mode === 'face') { this.desiredTarget.set(0, 0, 0.2); this.desiredRadius = 4.6; }
      if (mode === 'gums') { this.desiredTarget.set(0, 0.18, 0.55); this.desiredRadius = 3.0; }
      if (mode === 'tooth') {
        const p = this.step && this.step.target ? v3(this.step.target) : v3(TARGET.tooth);
        this.desiredTarget.copy(p); this.desiredRadius = 1.75;
      }
    }

    _renderTray() {
      const recommended = this.def.tools;
      this.mount.querySelector('#sim-tools').innerHTML = TOOLS.map((tool) => {
        const rec = recommended.includes(tool.id);
        return '<div class="tool-card' + (rec ? ' recommended' : '') + (this.equipped === tool.id ? ' equipped' : '') + '" draggable="true" data-tool="' + tool.id + '">' +
          '<span class="tool-icon" style="background:' + tool.colour + '33">' + tool.icon + '</span>' +
          '<span class="tool-copy"><strong>' + this.esc(tool.name) + '</strong><small>' + this.esc(tool.hint) + '</small></span>' +
          (rec ? '<span class="rec-dot" title="Recommended for this procedure"></span>' : '') +
          '</div>';
      }).join('');
      Object.keys(this.trayItems).forEach((id) => { this.trayItems[id].visible = this.equipped !== id; });
    }

    _equip(id) {
      if (this.finished) return;
      if (this.equipped === id) return;
      if (this.equipped) this._unequip(false);
      this.equipped = id;
      this.metrics.toolChanges += 1;
      this.metrics.picks += 1;
      const expected = this.step.tool || this.step.requiresTool;
      if (expected === id) this.metrics.correctPicks += 1;
      else {
        this._raiseWarning('Wrong instrument for this step: ' + this.esc(TOOLS.find((t) => t.id === id).name) + '.', 'warn');
        if (this.step.id === 'access' && id !== 'drill') this.metrics.highRisk += 1;
      }
      this.toolGroup.clear();
      this.toolGroup.add(buildToolModel(id));
      this.lastActionAt = performance.now();
      this._renderTray();
      this._renderLive();
    }

    _unequip(record) {
      if (!this.equipped) return;
      if (record) this.metrics.toolChanges += 1;
      this.equipped = null;
      this.acting = false;
      this.progress = 0;
      this.toolGroup.clear();
      this.lastActionAt = performance.now();
      this._renderTray();
      this._renderLive();
    }

    _startStep(index) {
      this.stepIndex = index;
      this.progress = 0;
      this.overdrillTimer = 0;
      this.deviationSamples = [];
      this.allDeviationSamples = [];
      this.cycleOut = false;
      this.dragStart = null;
      this.wrongDirectionFlagged = false;
      this.reps = 0;
      this.stepStartAt = performance.now();
      this.lastActionAt = this.stepStartAt;
      this.hesitationRecorded = false;
      if (this.step.target) {
        this.targetRing.position.copy(v3(this.step.target));
        this.targetCore.position.copy(v3(this.step.target));
        this.targetRing.visible = true;
        this.targetCore.visible = true;
      } else {
        this.targetRing.visible = false;
        this.targetCore.visible = false;
      }
      if (this.step.kind === 'ui') {
        const btn = this.mount.querySelector('#sim-ui-action');
        btn.innerHTML = '<button class="btn primary wide" data-ui="complete">' + this.esc(this.step.uiAction) + '</button>' +
          '<button class="link-danger" data-ui="skip">' + this.esc(this.step.skipLabel || 'Skip step') + '</button>';
      } else {
        this.mount.querySelector('#sim-ui-action').innerHTML = '';
      }
    }

    _completeStep() {
      if (this.finished) return;
      const step = this.step;
      this.stepLog.push({ id: step.id, at: ((performance.now() - this.clockStart) / 1000).toFixed(1) });
      if (this.procedureId === 'extraction' && step.id === 'deliver') {
        this.metrics.extractionAt = performance.now();
        if (this.heroTooth) this.heroTooth.visible = false;
        if (this.cavityMesh) {
          this.cavityMesh.position.set(TARGET.socket.x, TARGET.socket.y, TARGET.socket.z);
          this.cavityMesh.visible = true;
        }
      }
      if (this.procedureId === 'extraction' && step.id === 'gauze') {
        if (this.gauzeMesh) this.gauzeMesh.visible = true;
        if (this.metrics.extractionAt) {
          this.metrics.bleedingDelay = (performance.now() - this.metrics.extractionAt) / 1000;
        }
      }
      if (this.heroTooth && this.heroBasePos && step.id === 'luxate') {
        this.heroTooth.rotation.z = 0;
      }
      this.acting = false;
      this.progress = 0;
      if (this.sprayGroup) this.sprayGroup.visible = false;
      this.lastActionAt = performance.now();
      if (this.stepIndex + 1 >= this.def.steps.length) this._finish();
      else { this._startStep(this.stepIndex + 1); this._renderSteps(); }
    }

    _renderSteps() {
      this.mount.querySelector('#sim-steps').innerHTML = this.def.steps.map((s, i) => {
        const state = i < this.stepIndex ? 'done' : i === this.stepIndex ? 'current' : 'upcoming';
        const toolName = s.tool ? (TOOLS.find((t) => t.id === s.tool) || {}).name : (s.requiresTool ? 'With ' + (TOOLS.find((t) => t.id === s.requiresTool) || {}).name : 'Check');
        return '<div class="step-item ' + state + '"><span class="step-index">' + (i < this.stepIndex ? '✓' : i + 1) + '</span><div><strong>' + this.esc(s.title) + '</strong><small>' + this.esc(toolName) + '</small></div></div>';
      }).join('');
      const step = this.step;
      this.mount.querySelector('#sim-step-pill').textContent = (this.stepIndex + 1) + '/' + this.def.steps.length + ' · ' + step.title;
      const prompt = this.mount.querySelector('#sim-instruction');
      if (prompt) prompt.textContent = step.instruction;
      const hint = this.mount.querySelector('#sim-hint');
      if (hint) hint.textContent = step.hint || '';
      this.mount.querySelector('#sim-gauge-wrap').classList.toggle('hidden', step.kind !== 'hold' && step.kind !== 'cycles');
      this.mount.querySelector('#sim-gauge-label').textContent = step.kind === 'cycles' ? 'Repetitions' : 'Depth / hold';
    }

    _raiseWarning(text, kind, id) {
      const existing = id && this.warnings.find((w) => w.id === id);
      if (existing && !existing.resolved) return;
      this.warnings.push({
        id: id || 'w' + (this.warnings.length + 1) + '_' + Math.round(performance.now()),
        text, kind: kind || 'warn', at: performance.now(),
        acked: false, acknowledgedAt: null, resolved: false
      });
      this._renderWarnings(true);
    }

    _renderWarnings(force) {
      const now = performance.now();
      if (!force && now - this.lastWarningRender < 250) return;
      this.lastWarningRender = now;
      this.warnings.forEach((w) => { if (!w.resolved && now - w.at > 6000) w.resolved = true; });
      const visible = this.warnings.slice(-4).reverse();
      this.mount.querySelector('#sim-warnings').innerHTML = visible.length ? visible.map((w) =>
        '<div class="warn-item ' + w.kind + (w.resolved ? ' resolved' : '') + '"><span>' + w.text + '</span>' +
        (w.acked ? '<em>✓ ack</em>' : w.resolved ? '<em>missed</em>' : '<button data-ack="' + w.id + '">Ack</button>') + '</div>'
      ).join('') : '<div class="feed-empty">No warnings. Good practice.</div>';
    }

    _renderLive() {
      const acc = this.metrics.picks ? Math.round((this.metrics.correctPicks / this.metrics.picks) * 100) : 100;
      this.mount.querySelector('#sim-accuracy').textContent = acc + '%';
      this.mount.querySelector('#sim-pressure').textContent = this.metrics.pressure;
      this.mount.querySelector('#sim-changes').textContent = this.metrics.toolChanges;
    }

    _pointerPosition(e) {
      const rect = this.canvas.getBoundingClientRect();
      this.pointerClient = { x: e.clientX, y: e.clientY };
      this.pointerNDC.set(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
    }

    _pointerDown(e) {
      if (this.finished) return;
      this._pointerPosition(e);
      this._updatePointerWorld();
      try { if (this.canvas.setPointerCapture) this.canvas.setPointerCapture(e.pointerId); } catch (err) { /* synthetic or already-released pointer */ }

      // Allow clicking 3D tools directly on the instrument tray
      if (e.button === 0 && this.trayItems) {
        const trayRay = new THREE.Raycaster();
        trayRay.setFromCamera(this.pointerNDC, this.camera);
        const visibleTrayMeshes = Object.values(this.trayItems).filter((m) => m.visible);
        const hits = trayRay.intersectObjects(visibleTrayMeshes, false);
        if (hits.length && hits[0].object.userData.toolId) {
          this._equip(hits[0].object.userData.toolId);
          return;
        }
      }

      const rotate = e.button === 2 || e.button === 1 || e.altKey || !this.equipped;
      if (rotate) {
        this.orbiting = true;
        this.orbitLast = { x: e.clientX, y: e.clientY };
        return;
      }
      this.lastActionAt = performance.now();
      const step = this.step;
      if (step.kind === 'ui') return;
      if (this.equipped !== step.tool) {
        this.metrics.picks += 1;
        this._raiseWarning('Wrong instrument. Use ' + (TOOLS.find((t) => t.id === step.tool) || {}).name + ' for this step.', 'warn', 'wrongtool');
        if (step.kind === 'click' && step.id === 'deliver') this.metrics.highRisk += 1;
        this._renderLive();
        return;
      }
      this.acting = true;
      this.progress = 0;
      this.deviationSamples = [];
      this.overdrillTimer = 0;
      this.dragStart = this.pointerWorld.clone();
      this.cycleOut = false;
      if (step.kind === 'click') this._evaluateClick();
    }

    _pointerMove(e) {
      this._pointerPosition(e);
      if (this.orbiting) {
        const dx = e.clientX - this.orbitLast.x, dy = e.clientY - this.orbitLast.y;
        this.theta -= dx * 0.006;
        this.phi = clamp(this.phi - dy * 0.006, 0.25, Math.PI - 0.25);
        this.orbitLast = { x: e.clientX, y: e.clientY };
        return;
      }
      const now = performance.now();
      const delta = this.lastPointerWorld ? this.pointerWorld.clone().sub(this.lastPointerWorld) : new THREE.Vector3();
      if (delta.length() > 0.012) {
        this.toolDir.lerp(delta.normalize(), 0.28).normalize();
      }
      this.lastPointerWorld = this.pointerWorld.clone();
      if (!this.acting) return;
      const step = this.step;
      const dt = Math.min(0.1, (now - (this.lastMoveAt || now)) / 1000);
      this.lastMoveAt = now;
      const speed = delta.length() / Math.max(dt, 0.016);
      if (speed > 1.45 && now - this.metrics.lastPressureAt > 850) {
        this.metrics.pressure += 1;
        this.metrics.lastPressureAt = now;
        this._raiseWarning('Excessive pressure: pointer movement too fast.', 'danger', 'pressure');
        this._renderLive();
      }
      if (step.kind === 'cycles') {
        const dist = this.pointerWorld.distanceTo(v3(step.target));
        this.allDeviationSamples.push(dist * MM_PER_UNIT);
        if (step.id === 'luxate' && this.heroTooth) {
          this.heroTooth.rotation.z = Math.sin(now * 0.012) * 0.16;
        }
        if (dist > 0.26) this.cycleOut = true;
        if (this.cycleOut && dist < 0.11) {
          this.cycleOut = false;
          this.reps = (this.reps || 0) + 1;
          this.lastActionAt = now;
          if (this.reps >= step.reps) this._completeStep();
        }
      }
      if (step.kind === 'drag' && this.dragStart) {
        const movement = this.pointerWorld.clone().sub(this.dragStart);
        if (step.id === 'deliver' && this.heroTooth && this.heroBasePos) {
          const lift = clamp(movement.y, -0.08, 0.45);
          this.heroTooth.position.y = this.heroBasePos.y - lift * 0.6;
        }
        if (step.direction === 'up' && movement.y < -0.24 && !this.wrongDirectionFlagged) {
          this.wrongDirectionFlagged = true;
          this.metrics.highRisk += 1;
          this._raiseWarning('Wrong traction direction — pull along the root axis.', 'danger', 'direction');
        }
        if (step.direction === 'up' && movement.y > (step.distance || 0.4) && !this.finished) this._completeStep();
      }
    }

    _pointerUp() {
      this.orbiting = false;
      if (!this.acting) return;
      this.acting = false;
      const step = this.step;
      if (step.kind === 'hold') {
        if (this.progress >= 0.95) this._completeStep();
        else {
          this.progress = 0;
          this._raiseWarning('Hold was released too early — step not completed.', 'warn', 'earlyrelease');
        }
      }
      if (step.kind === 'cycles') { this.reps = 0; this.cycleOut = false; }
      this.progress = 0;
      this.lastMoveAt = performance.now();
    }

    _evaluateClick() {
      const step = this.step;
      const dist = this.pointerWorld.distanceTo(v3(step.target));
      this.deviationSamples.push(dist * MM_PER_UNIT);
      this.allDeviationSamples.push(dist * MM_PER_UNIT);
      if (dist <= step.tolerance) {
        this._completeStep();
      } else if (dist > step.tolerance * 2.2) {
        this.metrics.highRisk += 1;
        this._raiseWarning('Wrong site — you are far from the highlighted target.', 'danger', 'wronsite');
      } else {
        this._raiseWarning('Missed the target. Aim for the green ring.', 'warn', 'missedtarget');
      }
    }

    _updateCamera() {
      this.viewTarget.lerp(this.desiredTarget, 0.09);
      this.radius += (this.desiredRadius - this.radius) * 0.09;
      const sinPhi = Math.sin(this.phi);
      this.camera.position.set(
        this.viewTarget.x + this.radius * sinPhi * Math.sin(this.theta),
        this.viewTarget.y + this.radius * Math.cos(this.phi),
        this.viewTarget.z + this.radius * sinPhi * Math.cos(this.theta)
      );
      this.camera.lookAt(this.viewTarget);
      if (this.face) this.face.visible = this.radius > 4.6;
    }

    _updatePointerWorld() {
      const planePoint = this.step && this.step.target ? v3(this.step.target) : this.viewTarget.clone();
      const normal = this.camera.getWorldDirection(new THREE.Vector3());
      const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal, planePoint);
      const ray = new THREE.Raycaster();
      ray.setFromCamera(this.pointerNDC, this.camera);
      const hit = ray.ray.intersectPlane(plane, new THREE.Vector3());
      this.pointerWorld.copy(hit || planePoint);
    }

    _updateTool() {
      if (!this.equipped) { this.guideLine.visible = false; return; }
      this.toolGroup.position.copy(this.pointerWorld).addScaledVector(this.toolDir, 0.45);
      this.toolGroup.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, -1), this.toolDir);
      const tip = this.pointerWorld.clone();
      const target = this.step && this.step.target ? v3(this.step.target) : this.viewTarget.clone();
      const positions = this.guideLine.geometry.attributes.position;
      positions.setXYZ(0, tip.x, tip.y, tip.z);
      positions.setXYZ(1, target.x, target.y, target.z);
      positions.needsUpdate = true;
      this.guideLine.visible = true;
      const dist = tip.distanceTo(target);
      const colour = dist < (this.step.tolerance || 0.5) ? 0x39d98a : dist < (this.step.tolerance || 0.5) * 2 ? 0xf0bd55 : 0xe46b6b;
      this.guideLine.material.color.setHex(colour);
      this.targetRing.material.color.setHex(colour);
      this.targetRing.quaternion.copy(this.camera.quaternion);
      this.targetCore.quaternion.copy(this.camera.quaternion);
      const ideal = new THREE.Vector3().fromArray(IDEAL_DIR).normalize();
      const alignment = this.toolDir.angleTo(ideal) * (180 / Math.PI);
      const alignEl = this.mount.querySelector('#sim-align');
      alignEl.textContent = 'Alignment: ' + Math.round(alignment) + '°';
      alignEl.className = 'align-pill ' + (alignment < 35 ? 'good' : alignment < 60 ? 'okay' : 'bad');
      this.mount.querySelector('#sim-deviation').textContent = 'Tip deviation: ' + (dist * MM_PER_UNIT).toFixed(2) + ' mm';
    }

    _updateAction(dt, now) {
      const step = this.step;
      if (this.sprayGroup) {
        const showSpray = this.acting && (this.equipped === 'drill' || this.equipped === 'irrigator' || this.equipped === 'syringe');
        this.sprayGroup.visible = showSpray;
        if (showSpray) {
          const target = step.target ? v3(step.target) : this.pointerWorld;
          this.sprayGroup.children.forEach((drop, idx) => {
            const phase = ((now * 0.004 + idx * 0.17) % 1);
            const angle = idx * 0.628;
            drop.position.set(
              target.x + Math.cos(angle) * phase * 0.14,
              target.y - phase * 0.16,
              target.z + Math.sin(angle) * phase * 0.14
            );
            drop.material.color.setHex(this.equipped === 'drill' ? 0xd9f2ff : 0x6ecbff);
          });
        }
      }
      if (this.acting && this.equipped === 'drill' && this.toolGroup.children[0]) {
        this.toolGroup.children[0].rotation.z += dt * 32;
      }
      if (step.kind !== 'hold' || !this.acting) return;
      const dist = this.pointerWorld.distanceTo(v3(step.target));
      if (dist <= step.tolerance * 1.7) {
        this.progress += dt / step.holdSec;
        this.deviationSamples.push(dist * MM_PER_UNIT);
        this.allDeviationSamples.push(dist * MM_PER_UNIT);
        const p = Math.min(1, this.progress);
        if ((step.id === 'pilot' || step.id === 'access') && this.cavityMesh) {
          this.cavityMesh.position.set(step.target.x, step.target.y, step.target.z);
          this.cavityMesh.scale.setScalar(0.35 + p * 0.65);
          this.cavityMesh.visible = true;
        }
        if (step.id === 'place' && this.implantMesh) {
          this.implantMesh.visible = true;
          this.implantMesh.position.y = TARGET.implant.y - 0.18 * (1 - p);
          this.implantMesh.rotation.y += dt * 10;
        }
        if (step.id === 'obturate' && this.guttaMesh) {
          this.guttaMesh.visible = true;
          this.guttaMesh.scale.y = Math.max(0.15, p);
        }
      } else {
        this._raiseWarning('Tip off target — hold progression paused.', 'warn', 'offtarget');
      }
      if (step.overdrill && this.progress >= 1) {
        this.overdrillTimer += dt;
        if (this.overdrillTimer > 0.55) {
          this.metrics.overdrill += 1;
          this.overdrillTimer = 0;
          this._raiseWarning('Over-drill: you passed the planned depth.', 'danger', 'overdrill');
        }
      } else if (!step.overdrill && this.progress >= 1) {
        this._completeStep();
      }
    }

    _updateHUD(now) {
      const elapsed = (now - this.clockStart) / 1000;
      const mm = String(Math.floor(elapsed / 60)).padStart(2, '0');
      const ss = String(Math.floor(elapsed % 60)).padStart(2, '0');
      this.mount.querySelector('#sim-time').textContent = mm + ':' + ss;
      const step = this.step;
      if (step.kind === 'cycles') {
        const reps = Math.min(this.reps || 0, step.reps);
        this.mount.querySelector('#sim-gauge-fill').style.width = (reps / step.reps) * 100 + '%';
        this.mount.querySelector('#sim-gauge-value').textContent = reps + '/' + step.reps;
      } else if (step.kind === 'hold') {
        this.mount.querySelector('#sim-gauge-fill').style.width = Math.min(100, this.progress * 100) + '%';
        this.mount.querySelector('#sim-gauge-value').textContent = Math.round(Math.min(1, this.progress) * 100) + '%';
      }
      if (!this.finished && now - this.lastActionAt > HESITATION_AFTER_SEC * 1000 && !this.hesitationRecorded) {
        this.hesitationRecorded = true;
        this.metrics.hesitation += 1;
        this._raiseWarning('Hesitation recorded — keep a steady rhythm.', 'warn', 'hesitation_' + this.stepIndex);
      }
      this._renderWarnings();
    }

    _loop() {
      if (!this.running) return;
      this.frame = requestAnimationFrame(() => this._loop());
      const now = performance.now();
      const dt = Math.min(0.08, (now - this.lastFrame) / 1000);
      this.lastFrame = now;
      if (this.jawPivot) {
        this.jawAngle += (this.targetJawAngle - this.jawAngle) * 0.12;
        this.jawPivot.rotation.x = this.jawAngle;
      }
      this._updateCamera();
      this._updatePointerWorld();
      this._updateTool();
      this._updateAction(dt, now);
      this._updateHUD(now);
      this.renderer.render(this.scene, this.camera);
    }

    _finish() {
      if (this.finished) return;
      this.finished = true;
      const totalSteps = this.def.steps.length;
      const completedSteps = this.stepLog.length;
      const completionRatio = totalSteps ? completedSteps / totalSteps : 1;

      if (completedSteps < totalSteps) {
        const remaining = this.def.steps.slice(completedSteps);
        remaining.forEach((s) => {
          if (s.kind === 'ui') {
            if (this.procedureId === 'anesthesia') this.metrics.missedCheck += 1;
            else this.metrics.highRisk += 1;
          }
        });
        if (this.procedureId === 'extraction' && this.metrics.extractionAt && !this.metrics.bleedingDelay) {
          this.metrics.bleedingDelay = (performance.now() - this.metrics.extractionAt) / 1000;
        }
      }

      const samples = this.allDeviationSamples.length ? this.allDeviationSamples : this.deviationSamples;
      const avgDeviation = samples.length
        ? samples.reduce((a, b) => a + b, 0) / samples.length
        : (completionRatio < 1 ? 1.5 : 0);
      const totalWarnings = this.warnings.length;
      const acked = this.warnings.filter((w) => w.acked).length;
      const rawAccuracy = this.metrics.picks
        ? (this.metrics.correctPicks / this.metrics.picks) * 100
        : (completionRatio === 1 ? 100 : 0);
      const features = {
        instrument_selection_accuracy_pct: Math.round(rawAccuracy * completionRatio),
        depth_deviation_mm_simulated: Math.round(avgDeviation * 100) / 100,
        overdrill_events_simulated: this.metrics.overdrill,
        pressure_violation_events_simulated: this.metrics.pressure,
        missed_anaesthesia_check_simulated: this.metrics.missedCheck,
        bleeding_control_delay_sec_simulated: Math.round(this.metrics.bleedingDelay * 10) / 10,
        hesitation_count: this.metrics.hesitation,
        tool_changes: this.metrics.toolChanges,
        warning_ack_rate_pct: totalWarnings ? Math.round((acked / totalWarnings) * 100) : (completionRatio === 1 ? 100 : 0),
        procedure_time_sec: Math.round((performance.now() - this.clockStart) / 1000),
        high_risk_attempt: this.metrics.highRisk
      };
      this._unequip(false);
      const finishBtn = this.mount.querySelector('#sim-finish');
      if (finishBtn) { finishBtn.disabled = true; finishBtn.textContent = 'Evaluating…'; }
      const shell = this.mount.querySelector('.sim-shell');
      if (shell) {
        const overlay = document.createElement('div');
        overlay.className = 'sim-eval-overlay';
        overlay.innerHTML = '<div class="sim-eval-card"><div class="sim-eval-spinner"></div><h3>Evaluating this attempt</h3><p>The Random Forest is scoring your 11 signals.</p></div>';
        shell.appendChild(overlay);
      }
      this.onComplete({
        procedureId: this.procedureId,
        features,
        steps: this.stepLog,
        durationSec: features.procedure_time_sec
      });
    }

    destroy() {
      this.running = false;
      if (this.frame) cancelAnimationFrame(this.frame);
      if (this.observer) this.observer.disconnect();
      this.ac.abort();
      if (this.renderer) this.renderer.dispose();
      this.mount.innerHTML = '';
    }
  }

  global.DentalSim = {
    procedures: PROCEDURES,
    tools: TOOLS,
    open(options) { return new Simulation(options); }
  };
})(window);
