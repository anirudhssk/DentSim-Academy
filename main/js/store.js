/* Local persistence layer: accounts, mentorship links, requests and attempts. */
(function (global) {
  'use strict';

  const DB_KEY = 'dentalSkillsLab.db.v1';
  const SESSION_KEY = 'dentalSkillsLab.session.v1';
  const memory = { db: null, session: null };

  function uid(prefix) {
    return prefix + '_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  function hashPassword(value) {
    // Lightweight demo hash (client-only prototype — not for production auth).
    const salt = 'dent skilled@2026';
    let h = 5381;
    const s = salt + value + salt;
    for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
    return (h >>> 0).toString(16) + '-' + s.length.toString(16);
  }

  function read(key, fallback, storage) {
    try {
      const raw = (storage || global.localStorage).getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) {
      return fallback;
    }
  }

  function write(key, value, storage) {
    try {
      (storage || global.localStorage).setItem(key, JSON.stringify(value));
    } catch (e) {
      /* in-memory fallback still keeps the app usable */
    }
  }

  function emptyDB() {
    return { version: 1, users: [], requests: [], attempts: [], notifications: [], seeded: false };
  }

  function getDB() {
    if (!memory.db) memory.db = read(DB_KEY, null) || emptyDB();
    return memory.db;
  }

  function saveDB() {
    write(DB_KEY, getDB());
  }

  function currentSession() {
    // Session lives in sessionStorage, so each browser tab can use a different role.
    memory.session = read(SESSION_KEY, null, global.sessionStorage);
    return memory.session;
  }

  function currentUser() {
    const s = currentSession();
    if (!s) return null;
    return getDB().users.find((u) => u.id === s.userId) || null;
  }

  function setSession(userId) {
    memory.session = { userId };
    write(SESSION_KEY, memory.session, global.sessionStorage);
  }

  function clearSession() {
    memory.session = null;
    try { global.sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* noop */ }
  }

  function findByEmail(email, role) {
    const e = String(email || '').trim().toLowerCase();
    return getDB().users.find((u) => u.email.toLowerCase() === e && (!role || u.role === role));
  }

  function findByStudentId(studentId) {
    const id = String(studentId || '').trim().toUpperCase();
    return getDB().users.find((u) => u.role === 'student' && u.studentId.toUpperCase() === id);
  }

  function login(email, password, role) {
    const user = findByEmail(email, role);
    if (!user) return { ok: false, error: 'No ' + role + ' account found with that email.' };
    if (user.passwordHash !== hashPassword(password)) return { ok: false, error: 'Incorrect password.' };
    setSession(user.id);
    return { ok: true, user };
  }

  function signup(data) {
    const role = data.role === 'mentor' ? 'mentor' : 'student';
    if (!data.name || !data.email || !data.password) return { ok: false, error: 'Please complete every field.' };
    if (data.password.length < 6) return { ok: false, error: 'Password must be at least 6 characters.' };
    if (findByEmail(data.email, role)) return { ok: false, error: 'An account with that email already exists.' };

    const db = getDB();
    const baseId = String(data.studentId || '').trim().toUpperCase() || (role === 'student' ? uid('STU-') : uid('MENT-'));
    if (role === 'student' && findByStudentId(baseId)) {
      return { ok: false, error: 'That student ID is already registered.' };
    }
    const user = {
      id: uid(role === 'mentor' ? 'ment' : 'stu'),
      role,
      studentId: role === 'student' ? baseId : null,
      targetStudentId: role === 'mentor' ? baseId : null,
      name: data.name.trim(),
      email: data.email.trim(),
      passwordHash: hashPassword(data.password),
      joinedAt: new Date().toISOString()
    };
    db.users.push(user);

    if (role === 'mentor' && baseId) {
      const student = findByStudentId(baseId);
      if (student) {
        db.requests.push({
          id: uid('req'),
          fromUserId: user.id,
          toUserId: student.id,
          type: 'mentor_link',
          status: 'pending',
          createdAt: new Date().toISOString(),
          message: user.name + ' would like to mentor you and review your simulation results.'
        });
        notify(student.id, 'New mentor request from ' + user.name + '.', 'request');
      } else {
        notify(user.id, 'No student with ID ' + baseId + ' yet. Use “Add student” once they register.', 'info');
      }
    }
    saveDB();
    setSession(user.id);
    return { ok: true, user };
  }

  function notify(userId, text, kind) {
    const db = getDB();
    db.notifications.unshift({
      id: uid('note'), userId, text, kind: kind || 'info', read: false, createdAt: new Date().toISOString()
    });
    saveDB();
  }

  function notificationsFor(userId) {
    return getDB().notifications.filter((n) => n.userId === userId);
  }

  function markNotificationRead(id) {
    const note = getDB().notifications.find((n) => n.id === id);
    if (note) { note.read = true; saveDB(); }
  }

  function markAllNotificationsRead(userId) {
    notificationsFor(userId).forEach((n) => { n.read = true; });
    saveDB();
  }

  function unreadCount(userId) {
    return notificationsFor(userId).filter((n) => !n.read).length;
  }

  function requestsFor(userId, status) {
    return getDB().requests.filter((r) => r.toUserId === userId && (!status || r.status === status));
  }

  function requestById(id) {
    return getDB().requests.find((r) => r.id === id);
  }

  function sendRequest(mentorId, studentIdText, message) {
    const student = findByStudentId(studentIdText);
    if (!student) return { ok: false, error: 'No student found with ID ' + studentIdText + '.' };
    const db = getDB();
    const existing = db.requests.find((r) => r.fromUserId === mentorId && r.toUserId === student.id && r.status === 'pending');
    if (existing) return { ok: false, error: 'A request is already waiting for this student.' };
    if (student.mentorIds && student.mentorIds.includes(mentorId)) return { ok: false, error: 'This student is already linked to you.' };
    const mentor = db.users.find((u) => u.id === mentorId);
    db.requests.push({
      id: uid('req'), fromUserId: mentorId, toUserId: student.id, type: 'mentor_link',
      status: 'pending', createdAt: new Date().toISOString(),
      message: (message || '').trim() || (mentor ? mentor.name : 'Your mentor') + ' would like to review your simulation results.'
    });
    notify(student.id, 'New mentor request from ' + (mentor ? mentor.name : 'a mentor') + '.', 'request');
    saveDB();
    return { ok: true };
  }

  function respondRequest(requestId, accept) {
    const db = getDB();
    const req = requestById(requestId);
    if (!req || req.status !== 'pending') return { ok: false, error: 'This request is no longer pending.' };
    const student = db.users.find((u) => u.id === req.toUserId);
    const mentor = db.users.find((u) => u.id === req.fromUserId);
    req.status = accept ? 'accepted' : 'declined';
    req.respondedAt = new Date().toISOString();
    if (accept && student && mentor) {
      student.mentorIds = Array.from(new Set((student.mentorIds || []).concat(mentor.id)));
      mentor.studentIds = Array.from(new Set((mentor.studentIds || []).concat(student.id)));
      notify(mentor.id, student.name + ' accepted your mentorship request.', 'success');
      notify(student.id, 'You are now linked with ' + mentor.name + '. They can view your results.', 'success');
    } else if (mentor) {
      notify(mentor.id, student ? student.name : 'The student' + ' declined your request.', 'info');
    }
    saveDB();
    return { ok: true };
  }

  function mentorStudents(mentorId) {
    const db = getDB();
    const mentor = db.users.find((u) => u.id === mentorId);
    const ids = mentor && mentor.studentIds ? mentor.studentIds : [];
    return ids.map((id) => db.users.find((u) => u.id === id)).filter(Boolean);
  }

  function addAttempt(userId, attempt) {
    const db = getDB();
    const record = Object.assign({ id: uid('att'), userId, submittedAt: new Date().toISOString() }, attempt);
    db.attempts.push(record);
    saveDB();
    return record;
  }

  function attemptsFor(userId) {
    return getDB().attempts.filter((a) => a.userId === userId).sort((a, b) => new Date(a.submittedAt) - new Date(b.submittedAt));
  }

  function bestPerformance(userId, procedureId) {
    return attemptsFor(userId)
      .filter((a) => a.procedureId === procedureId)
      .reduce((max, a) => Math.max(max, a.performance || 0), 0);
  }

  const GATE_PROCEDURES = ['anesthesia', 'extraction', 'implant'];

  function gateProgress(userId) {
    return GATE_PROCEDURES.map((id) => ({ procedureId: id, best: bestPerformance(userId, id), passed: bestPerformance(userId, id) > 90 }));
  }

  function isRootUnlocked(userId) {
    return gateProgress(userId).every((p) => p.passed);
  }

  function demoAttempt(userId, procedureId, features, daysAgo, performance) {
    const ml = global.DentalML;
    const predicted = ml ? ml.predictPerformance(features) : performance;
    return addAttempt(userId, {
      procedureId,
      features,
      performance: typeof performance === 'number' ? performance : predicted.score,
      probabilities: predicted.probabilities,
      submittedAt: new Date(Date.now() - daysAgo * 86400000).toISOString(),
      feedback: ml ? ml.explain(features) : [],
      demo: true
    });
  }

  function ensureSeed() {
    const db = getDB();
    if (db.seeded) return;
    db.seeded = true;

    const student = {
      id: 'stu_demo_1001', role: 'student', studentId: 'STU-1001', name: 'Aanya Rao',
      email: 'student@dentlab.demo', passwordHash: hashPassword('demo1234'),
      mentorIds: ['ment_demo_204'], joinedAt: new Date(Date.now() - 24 * 86400000).toISOString()
    };
    const mentor = {
      id: 'ment_demo_204', role: 'mentor', studentId: null, targetStudentId: 'STU-1001',
      name: 'Dr. Meera Nair', email: 'mentor@dentlab.demo', passwordHash: hashPassword('demo1234'),
      studentIds: ['stu_demo_1001'], joinedAt: new Date(Date.now() - 23 * 86400000).toISOString()
    };
    db.users.push(student, mentor);

    demoAttempt(student.id, 'anesthesia', {
      instrument_selection_accuracy_pct: 80, depth_deviation_mm_simulated: 0.9,
      overdrill_events_simulated: 0, pressure_violation_events_simulated: 3,
      missed_anaesthesia_check_simulated: 1, bleeding_control_delay_sec_simulated: 2,
      hesitation_count: 4, tool_changes: 8, warning_ack_rate_pct: 60,
      procedure_time_sec: 190, high_risk_attempt: 1
    }, 12);
    demoAttempt(student.id, 'anesthesia', {
      instrument_selection_accuracy_pct: 92, depth_deviation_mm_simulated: 0.4,
      overdrill_events_simulated: 0, pressure_violation_events_simulated: 0,
      missed_anaesthesia_check_simulated: 0, bleeding_control_delay_sec_simulated: 2,
      hesitation_count: 2, tool_changes: 5, warning_ack_rate_pct: 95,
      procedure_time_sec: 125, high_risk_attempt: 0
    }, 7);
    demoAttempt(student.id, 'extraction', {
      instrument_selection_accuracy_pct: 98, depth_deviation_mm_simulated: 0.2,
      overdrill_events_simulated: 0, pressure_violation_events_simulated: 0,
      missed_anaesthesia_check_simulated: 0, bleeding_control_delay_sec_simulated: 2,
      hesitation_count: 1, tool_changes: 3, warning_ack_rate_pct: 100,
      procedure_time_sec: 120, high_risk_attempt: 0
    }, 5);
    demoAttempt(student.id, 'implant', {
      instrument_selection_accuracy_pct: 97, depth_deviation_mm_simulated: 0.25,
      overdrill_events_simulated: 0, pressure_violation_events_simulated: 0,
      missed_anaesthesia_check_simulated: 0, bleeding_control_delay_sec_simulated: 0,
      hesitation_count: 1, tool_changes: 4, warning_ack_rate_pct: 100,
      procedure_time_sec: 135, high_risk_attempt: 0
    }, 2);

    db.notifications.push({
      id: uid('note'), userId: student.id, kind: 'info', read: true,
      text: 'Welcome to the Dental Skills Lab. Complete three simulations above 90 to unlock root canal.',
      createdAt: new Date(Date.now() - 20 * 86400000).toISOString()
    });
    saveDB();
  }

  // Keep other tabs in sync without breaking in-memory mutations during a single operation.
  if (global.addEventListener) {
    global.addEventListener('storage', (e) => {
      if (e.key === DB_KEY) memory.db = read(DB_KEY, null) || emptyDB();
    });
  }

  global.DentalStore = {
    getDB, saveDB, uid, hashPassword, currentUser, currentSession, setSession, clearSession,
    login, signup, findByStudentId, findByEmail, notify, notificationsFor, unreadCount,
    markNotificationRead, markAllNotificationsRead, requestsFor, requestById, sendRequest,
    respondRequest, mentorStudents, addAttempt, attemptsFor, bestPerformance, gateProgress,
    isRootUnlocked, ensureSeed, GATE_PROCEDURES
  };
})(window);
