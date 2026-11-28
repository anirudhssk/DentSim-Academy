/* Application shell: authentication, navigation, notifications and results. */
(function (global) {
  'use strict';

  const Store = global.DentalStore;
  const ML = global.DentalML;
  const Content = global.DentalContent;
  const Charts = global.DentalCharts;
  const esc = Charts.esc;

  const state = { notifOpen: false, authMode: 'login', role: 'student', sim: null, selectedStudentId: null, lastResult: null };
  let viewRoot, headerRoot, modalRoot, toastStack;

  const PROCEDURE_NAMES = {
    anesthesia: 'Anaesthesia injection',
    extraction: 'Tooth removal',
    implant: 'Implant placement',
    rootcanal: 'Root canal treatment'
  };

  function init() {
    Store.ensureSeed();
    viewRoot = document.getElementById('view-root');
    headerRoot = document.getElementById('app-header');
    modalRoot = document.getElementById('modal-root');
    toastStack = document.getElementById('toast-stack');

    document.addEventListener('click', (e) => {
      if (e.target.closest('[data-logout]')) { Store.clearSession(); state.notifOpen = false; global.location.hash = ''; render(); return; }
      if (e.target.closest('[data-bell]')) { state.notifOpen = !state.notifOpen; renderNotifications(); return; }
      if (e.target.closest('[data-close-notif]')) { state.notifOpen = false; renderNotifications(); return; }
      if (e.target.closest('[data-modal-close]')) { closeModal(); return; }
      if (e.target.closest('[data-add-student]')) { openAddStudentModal(); return; }
      if (e.target.closest('[data-student-select]')) {
        state.selectedStudentId = e.target.closest('[data-student-select]').dataset.studentSelect;
        renderView();
        return;
      }
      const reqBtn = e.target.closest('[data-request]');
      if (reqBtn) {
        const result = Store.respondRequest(reqBtn.dataset.request, reqBtn.dataset.action === 'accept');
        toast(result.ok ? (reqBtn.dataset.action === 'accept' ? 'Mentor request accepted.' : 'Mentor request declined.') : result.error, result.ok ? 'success' : 'error');
        renderNotifications();
        renderView();
        return;
      }
      if (!e.target.closest('#notification-dropdown')) {
        const outside = e.target.closest('[data-bell]');
        if (!outside && state.notifOpen) { state.notifOpen = false; renderNotifications(); }
      }
    });

    global.addEventListener('hashchange', () => { destroySim(); render(); });
    render();
  }

  function currentHash() {
    const hash = (global.location.hash || '').replace(/^#\/?/, '');
    return hash || null;
  }

  function go(path) {
    if (currentHash() === path) render();
    else global.location.hash = '#/' + path;
  }

  function render() {
    const user = Store.currentUser();
    if (!user) { headerRoot.innerHTML = ''; renderAuth(); return; }
    if (currentHash() === 'lab' && user.role !== 'student') go('results');
    if (!currentHash()) go(user.role === 'student' ? 'home' : 'results');
    renderHeader(user);
    renderView();
    renderNotifications();
  }

  function renderHeader(user) {
    const nav = user.role === 'student'
      ? [['home', 'Home'], ['procedures', 'Procedures'], ['lab', 'Simulation lab'], ['results', 'Results']]
      : [['results', 'Student results']];
    const active = currentHash() || (user.role === 'student' ? 'home' : 'results');
    headerRoot.innerHTML =
      '<div class="brand"><span class="brand-mark">🦷</span><span>Dent<span class="brand-accent">Sim</span> Academy<small>Procedural skills lab</small></span></div>' +
      '<nav class="main-nav">' + nav.map(([path, label]) =>
        '<a href="#/' + path + '" class="nav-link' + (active === path ? ' active' : '') + '">' + label + '</a>').join('') + '</nav>' +
      '<div class="header-actions"><div class="notification-wrap"><button class="bell" data-bell aria-label="Notifications">🔔<span id="bell-badge" class="badge hidden">0</span></button><div id="notification-dropdown" class="notification-dropdown hidden"></div></div>' +
      '<div class="user-chip"><span class="avatar">' + esc(user.name.charAt(0).toUpperCase()) + '</span><span class="user-copy"><strong>' + esc(user.name) + '</strong><small>' + (user.role === 'mentor' ? 'Mentor' : 'Student · ' + esc(user.studentId)) + '</small></span></div>' +
      '<button class="btn ghost small" data-logout>Log out</button></div>';
  }

  function renderNotifications() {
    const dropdown = document.getElementById('notification-dropdown');
    if (!dropdown) return;
    const user = Store.currentUser();
    if (!user) return;
    dropdown.classList.toggle('hidden', !state.notifOpen);
    if (!state.notifOpen) { updateBell(); return; }
    const pending = Store.requestsFor(user.id, 'pending');
    const notes = Store.notificationsFor(user.id).slice(0, 12);
    dropdown.innerHTML =
      '<div class="notification-head"><strong>Notifications</strong><button data-close-notif aria-label="Close">✕</button></div>' +
      '<div class="notification-body">' +
      (user.role === 'student' && pending.length
        ? '<div class="notif-section-title">Mentor requests</div>' + pending.map((r) => {
            const mentor = Store.getDB().users.find((u) => u.id === r.fromUserId);
            return '<div class="request-card"><p><strong>' + esc(mentor ? mentor.name : 'A mentor') + '</strong> wants to mentor you and view your results.</p>' +
              '<div class="request-actions"><button class="btn primary tiny" data-request="' + r.id + '" data-action="accept">Accept</button>' +
              '<button class="btn subtle tiny" data-request="' + r.id + '" data-action="decline">Decline</button></div></div>';
          }).join('')
        : '') +
      '<div class="notif-section-title">Activity</div>' +
      (notes.length ? notes.map((n) => '<div class="note' + (n.read ? '' : ' unread') + '"><span>' + esc(n.text) + '</span><small>' + timeAgo(n.createdAt) + '</small></div>').join('') : '<div class="note muted">Nothing new yet.</div>') +
      '</div>' +
      '<button class="notification-foot" id="mark-all-read" data-mark-all>Mark all as read</button>';
    const markAll = dropdown.querySelector('[data-mark-all]');
    if (markAll) markAll.addEventListener('click', () => { Store.markAllNotificationsRead(user.id); renderNotifications(); });
    updateBell();
  }

  function updateBell() {
    const user = Store.currentUser();
    const badge = document.getElementById('bell-badge');
    if (!badge || !user) return;
    const count = Store.unreadCount(user.id) + (user.role === 'student' ? Store.requestsFor(user.id, 'pending').length : 0);
    badge.textContent = count;
    badge.classList.toggle('hidden', count === 0);
  }

  function toast(text, kind) {
    const el = document.createElement('div');
    el.className = 'toast ' + (kind || 'info');
    el.textContent = text;
    toastStack.appendChild(el);
    setTimeout(() => { el.classList.add('leaving'); setTimeout(() => el.remove(), 300); }, 4200);
  }

  function showModal(html) {
    modalRoot.innerHTML = '<div class="modal-overlay"><div class="modal-card" data-modal-stop>' + html + '</div></div>';
    const overlay = modalRoot.querySelector('.modal-overlay');
    overlay.addEventListener('click', (e) => { if (e.target === overlay) closeModal(); });
  }
  function closeModal() { modalRoot.innerHTML = ''; }

  function timeAgo(dateString) {
    const diff = (Date.now() - new Date(dateString).getTime()) / 1000;
    if (diff < 60) return 'just now';
    if (diff < 3600) return Math.floor(diff / 60) + 'm ago';
    if (diff < 86400) return Math.floor(diff / 3600) + 'h ago';
    return Math.floor(diff / 86400) + 'd ago';
  }

  function renderAuth() {
    const mode = state.authMode;
    const role = state.role;
    const isSignup = mode === 'signup';
    viewRoot.innerHTML =
      '<div class="auth-page"><div class="auth-art">' +
        '<div class="auth-art-inner"><span class="auth-glyph">🦷</span><h1>Practice the theprocedure.<br>Protect the patient.</h1>' +
        '<p>A measured virtual lab for dentistry students — four procedures, eleven performance signals and a Random Forest coach that tells you exactly where to improve.</p>' +
        '<div class="auth-features"><span>◉ Orbit & zoom into the gums</span><span>◉ Tool carrier & guided instruments</span><span>◉ Mentor-reviewed results</span></div></div></div>' +
        '<div class="auth-form-side"><div class="auth-card">' +
          '<div class="role-switch"><button data-role="student" class="' + (role === 'student' ? 'active' : '') + '">I am a student</button><button data-role="mentor" class="' + (role === 'mentor' ? 'active' : '') + '">I am a mentor</button></div>' +
          '<h2>' + (isSignup ? 'Create your account' : 'Welcome back') + '</h2>' +
          '<p class="muted">' + (isSignup ? (role === 'student' ? 'Start practising today.' : 'Create a mentor account and send a request to a student.') : 'Sign in to continue to the lab.') + '</p>' +
          '<form id="auth-form">' +
            (isSignup ? '<label>' + (role === 'student' ? 'Student ID' : 'Student ID you mentor') + '<input name="studentId" placeholder="' + (role === 'student' ? 'STU-1001' : 'STU-1001') + '" required></label>' : '') +
            (isSignup ? '<label>Full name<input name="name" placeholder="Your name" required></label>' : '') +
            '<label>Email<input name="email" type="email" placeholder="you@example.com" required></label>' +
            '<label>Password<input name="password" type="password" placeholder="' + (isSignup ? 'At least 6 characters' : 'Your password') + '" required></label>' +
            '<button class="btn primary wide" type="submit">' + (isSignup ? 'Create account' : 'Sign in') + '</button>' +
          '</form>' +
          '<p class="auth-toggle">' + (isSignup ? 'Already have an account?' : 'New to DentSim?') + ' <button data-auth-mode="' + (isSignup ? 'login' : 'signup') + '">' + (isSignup ? 'Sign in' : 'Create account') + '</button></p>' +
          '<div class="demo-box"><strong>Demo accounts</strong><span>Student: student@dentlab.demo / demo1234</span><span>Mentor: mentor@dentlab.demo / demo1234</span></div>' +
        '</div></div></div>';

    viewRoot.querySelectorAll('[data-role]').forEach((btn) => btn.addEventListener('click', () => { state.role = btn.dataset.role; renderAuth(); }));
    viewRoot.querySelector('[data-auth-mode]').addEventListener('click', () => { state.authMode = state.authMode === 'login' ? 'signup' : 'login'; renderAuth(); });
    viewRoot.querySelector('#auth-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const data = Object.fromEntries(new FormData(form));
      data.role = state.role;
      const result = isSignup ? Store.signup(data) : Store.login(data.email, data.password, state.role);
      if (!result.ok) { toast(result.error, 'error'); return; }
      state.authMode = 'login';
      state.selectedStudentId = null;
      render();
      toast('Signed in as ' + result.user.name, 'success');
    });
  }

  function destroySim() {
    if (state.sim) { state.sim.destroy(); state.sim = null; }
  }

  function renderView() {
    destroySim();
    const user = Store.currentUser();
    let route = currentHash() || (user.role === 'student' ? 'home' : 'results');
    // Mentors never get access to the student-only pages, even via a manual hash.
    if (user.role === 'mentor' && route !== 'results') route = 'results';
    if (route === 'home') renderHome(user);
    else if (route === 'procedures') renderProcedures(user);
    else if (route === 'lab') renderLab(user);
    else if (route === 'results') renderResults(user);
    else renderHome(user);
    window.scrollTo({ top: 0 });
  }

  function renderHome(user) {
    const attempts = Store.attemptsFor(user.id);
    const best = attempts.reduce((m, a) => Math.max(m, a.performance || 0), 0);
    const gate = Store.gateProgress(user.id);
    viewRoot.innerHTML =
      '<div class="page"><section class="hero">' +
        '<div class="hero-copy"><span class="eyebrow">DENTAL PROCEDURAL TRAINING</span><h1>Small errors in practice become big errors in the clinic.</h1>' +
        '<p>DentSim gives you a safe place to repeat injections, extractions and implant placement — with precise feedback on depth, pressure, instrument choice and hesitation before you ever touch a patient.</p>' +
        '<div class="hero-actions"><a href="#/lab" class="btn primary large">Enter simulation lab</a><a href="#/procedures" class="btn ghost large">Read procedure theory</a></div></div>' +
        '<div class="hero-card"><div class="hero-card-top"><span>Live model</span><span class="live-dot">● Random Forest</span></div>' +
        '<div class="hero-score">' + (attempts.length ? Math.round(best) : '—') + '<small>best score</small></div>' +
        '<div class="hero-card-rows"><div><span>Attempts logged</span><strong>' + attempts.length + '</strong></div><div><span>Gate procedures passed</span><strong>' + gate.filter((g) => g.passed).length + '/3</strong></div><div><span>Root canal</span><strong>' + (Store.isRootUnlocked(user.id) ? 'Unlocked' : 'Locked') + '</strong></div></div></div>' +
      '</section>' +
      '<section class="section"><div class="section-head"><div><span class="eyebrow">WHY THIS MATTERS</span><h2>Hazards of low-effort learning</h2></div><p>Watching a procedure once is not competence. These are the failures the lab is designed to catch early.</p></div>' +
        '<div class="hazard-grid">' + Content.HAZARDS.map((h) => '<article class="hazard-card ' + h.colour + '"><div class="hazard-icon">' + h.icon + '</div><span class="risk-chip">' + h.level + ' risk</span><h3>' + h.title + '</h3><p>' + h.body + '</p></article>').join('') + '</div></section>' +
      '<section class="section"><div class="info-band"><div><h3>Deliberate practice, measured</h3><p>Every attempt records 11 signals. A Random Forest classifier trained on 1,500 simulated cases converts them into a performance score and highlights your weakest habits.</p></div><div class="info-band-stats"><div><strong>11</strong><span>signals captured</span></div><div><strong>70</strong><span>decision trees</span></div><div><strong>4</strong><span>procedures</span></div></div></div></section></div>';
  }

  function renderProcedures(user) {
    const unlock = Store.isRootUnlocked(user.id);
    viewRoot.innerHTML =
      '<div class="page"><section class="page-head"><span class="eyebrow">THEORY ROOM</span><h1>Procedure theory</h1><p>Read the why before you practise the how. Each simulation follows these steps exactly.</p></section>' +
      '<div class="theory-grid">' + Content.PROCEDURE_THEORY.map((p) => {
        const locked = p.id === 'rootcanal' && !unlock;
        return '<article class="theory-card' + (locked ? ' locked-card' : '') + '"><div class="theory-number">' + p.number + '</div><span class="muted">' + p.duration + '</span><h2>' + p.title + '</h2><p>' + p.summary + '</p>' +
          '<details><summary>Read the theory</summary>' + p.sections.map((s) => '<div class="theory-section"><h4>' + s.h + '</h4><p>' + s.p + '</p></div>').join('') + '</details>' +
          '<div class="key-points">' + p.keyPoints.map((k) => '<span>' + k + '</span>').join('') + '</div>' +
          (locked ? '<div class="locked-note">🔒 Unlocks when the first three simulations each score above 90.</div>' : '') + '</article>';
      }).join('') + '</div></div>';
  }

  function renderLab(user) {
    const gate = Store.gateProgress(user.id);
    const unlocked = gate.every((g) => g.passed);
    const cards = [
      { id: 'anesthesia', icon: '💉', desc: 'Infiltration, aspiration and slow deposition.', locked: false },
      { id: 'extraction', icon: '🦷', desc: 'Release, luxate and deliver along the root axis.', locked: false },
      { id: 'implant', icon: '🔩', desc: 'Mark, pilot drill, irrigate and seat the fixture.', locked: false },
      { id: 'rootcanal', icon: '🌀', desc: 'Access, shape, irrigate, obturate and seal.', locked: !unlocked }
    ];
    viewRoot.innerHTML =
      '<div class="page"><section class="page-head lab-head"><div><span class="eyebrow">SIMULATION LAB</span><h1>Choose a procedure</h1><p>Drag to rotate the mouth, scroll to zoom from face to gums to tooth, and take instruments from the carrier.</p></div>' +
        '<div class="lab-tip"><strong>Controls</strong><span>Left-drag: rotate (no tool)</span><span>Scroll: zoom</span><span>Tool: pointer-guided</span></div></section>' +
      '<div id="lab-content"><div class="lab-grid">' + cards.map((c) => {
        const attempts = Store.attemptsFor(user.id).filter((a) => a.procedureId === c.id);
        const best = attempts.reduce((m, a) => Math.max(m, a.performance || 0), 0);
        return '<article class="lab-card' + (c.locked ? ' locked' : '') + '"><div class="lab-card-icon">' + c.icon + '</div><div class="lab-card-body"><h3>' + PROCEDURE_NAMES[c.id] + '</h3><p>' + c.desc + '</p>' +
          '<div class="lab-card-meta"><span>' + (attempts.length ? attempts.length + ' attempt' + (attempts.length > 1 ? 's' : '') : 'Not attempted') + '</span><span>' + (best ? 'Best ' + Math.round(best) : 'No score yet') + '</span></div></div>' +
          '<button class="btn ' + (c.locked ? 'subtle' : 'primary') + '" data-start="' + c.id + '"' + (c.locked ? ' disabled' : '') + '>' + (c.locked ? '🔒 Locked' : 'Enter lab →') + '</button></article>';
      }).join('') + '</div>' +
      '<div class="gate-card"><div><h3>Root canal unlock gate</h3><p>Score more than 90 in each of the first three procedures. Your best attempt for each one counts.</p></div><div class="gate-progress">' + gate.map((g) =>
        '<div class="gate-item"><span>' + PROCEDURE_NAMES[g.procedureId] + '</span><div class="gate-bar"><div style="width:' + Math.min(100, g.best) + '%" class="' + (g.passed ? 'passed' : '') + '"></div></div><strong>' + (g.best ? Math.round(g.best) + (g.passed ? ' ✓' : '') : '—') + '</strong></div>').join('') + '</div></div></div>' +
      '<div id="sim-root" class="hidden"></div></div>';

    viewRoot.querySelectorAll('[data-start]').forEach((btn) => btn.addEventListener('click', () => startSimulation(btn.dataset.start, user)));
  }

  function startSimulation(procedureId, user) {
    const wasUnlocked = Store.isRootUnlocked(user.id);
    document.getElementById('lab-content').classList.add('hidden');
    const mount = document.getElementById('sim-root');
    mount.classList.remove('hidden');
    try {
      state.sim = global.DentalSim.open({
        mount, procedureId,
        onExit: () => { destroySim(); renderView(); },
        onComplete: (result) => {
          const record = Store.addAttempt(user.id, result);
          destroySim();
          const nowUnlocked = Store.isRootUnlocked(user.id);
          const justUnlocked = !wasUnlocked && nowUnlocked;
          if (justUnlocked) Store.notify(user.id, 'Root canal simulation unlocked — all three gate procedures scored above 90.', 'success');
          showResultModal(record, justUnlocked, user);
          renderView();
          renderNotifications();
        }
      });
    } catch (err) {
      console.error(err);
      mount.innerHTML = '<div class="empty-state"><h3>The 3D lab could not start</h3><p>' + esc(err.message) + '</p></div>';
      document.getElementById('lab-content').classList.remove('hidden');
    }
  }

  function showResultModal(record, justUnlocked, user) {
    const p = record.performance;
    showModal(
      '<button class="modal-close" data-modal-close>✕</button>' +
      '<div class="result-modal-head">' + Charts.scoreRing(p, 104) + '<div><span class="eyebrow">ATTEMPT COMPLETE</span><h2>' + Math.round(p) + ' / 100</h2><p>' + esc(record.label || '') + ' · ' + PROCEDURE_NAMES[record.procedureId] + '</p></div></div>' +
      (justUnlocked ? '<div class="unlock-banner">🎉 Root canal simulation unlocked! All three gate procedures are above 90.</div>' : '') +
      (record.feedback && record.feedback.length
        ? '<h3>Where to focus next</h3><ul class="feedback-list">' + record.feedback.slice(0, 4).map((f) => '<li><strong>' + esc(metricLabel(f.key)) + ':</strong> ' + esc(f.message) + '</li>').join('') + '</ul>'
        : '<div class="all-clear">✓ No weak signals detected. Excellent work.</div>') +
      '<div class="modal-actions"><button class="btn ghost" data-modal-close>Back to lab</button><button class="btn primary" id="modal-results">View results</button></div>'
    );
    document.getElementById('modal-results').addEventListener('click', () => { closeModal(); go('results'); });
  }

  function metricLabel(key) { return (Content.METRIC_INFO[key] || {}).label || key; }

  function renderResults(user) {
    let student = user;
    if (user.role === 'mentor') {
      const students = Store.mentorStudents(user.id);
      if (!students.length) {
        viewRoot.innerHTML = '<div class="page"><section class="page-head"><span class="eyebrow">MENTOR DASHBOARD</span><h1>Student results</h1><p>No students linked yet.</p></section>' +
          '<div class="empty-state"><span class="empty-icon">🧑‍🎓</span><h3>Add a student to get started</h3><p>Enter their student ID and send a request. They must accept before you can see their results.</p><button class="btn primary" data-add-student>Add student</button></div></div>';
        return;
      }
      student = students.find((s) => s.id === state.selectedStudentId) || students[0];
      state.selectedStudentId = student.id;
    }
    const attempts = Store.attemptsFor(student.id);
    const latest = attempts[attempts.length - 1];
    const gate = Store.gateProgress(student.id);
    const summary = {
      best: attempts.reduce((m, a) => Math.max(m, a.performance || 0), 0),
      average: attempts.length ? Math.round(attempts.reduce((sum, a) => sum + a.performance, 0) / attempts.length) : 0
    };
    const linePoints = attempts.map((a, i) => ({ label: '#' + (i + 1), value: a.performance }));
    const metrics = latest ? ML.FEATURE_KEYS.map((key) => {
      const info = Content.METRIC_INFO[key];
      const value = latest.features[key] || 0;
      let pct;
      if (info.higherBetter) pct = clamp((value / (info.good || 1)) * 100, 0, 100);
      else if (info.good === 0) pct = value === 0 ? 100 : Math.max(5, 100 / (1 + value * 1.5));
      else pct = clamp((info.good / Math.max(value, 0.01)) * 100, 0, 100);
      return { label: info.label, value: pct, display: value + info.unit, max: 100 };
    }) : [];
    const axes = latest ? skillAxes(latest.features) : [];

    viewRoot.innerHTML =
      '<div class="page"><section class="page-head results-head"><div><span class="eyebrow">' + (user.role === 'mentor' ? 'MENTOR DASHBOARD' : 'YOUR PROGRESS') + '</span><h1>' + (user.role === 'mentor' ? 'Results for ' + esc(student.name) : 'Your results') + '</h1>' +
        '<p>' + (user.role === 'mentor' ? 'Read-only view of linked student performance.' : 'Every simulation, every signal, and a plain-language view of where to improve.') + '</p></div>' +
        (user.role === 'mentor' ? '<button class="btn primary" data-add-student>Add student</button>' : '') + '</section>' +
      (user.role === 'mentor' ? '<div class="student-tabs">' + Store.mentorStudents(user.id).map((s) => '<button data-student-select="' + s.id + '" class="' + (s.id === student.id ? 'active' : '') + '">' + esc(s.name) + ' <small>' + esc(s.studentId) + '</small></button>').join('') + '</div>' : '') +
      '<div class="summary-grid">' +
        summaryCard('Best performance', summary.best, 'out of 100') + summaryCard('Average performance', summary.average, 'out of 100') +
        summaryCard('Attempts logged', attempts.length, 'across procedures') +
        summaryCard('Root canal', Store.isRootUnlocked(student.id) ? 'Unlocked' : 'Locked', Store.isRootUnlocked(student.id) ? 'Ready to practise' : '3 procedures to pass') + '</div>' +
      (attempts.length ? '<div class="results-grid">' +
        '<section class="card chart-card"><div class="card-head"><h3>Performance over attempts</h3><span>Random Forest predicted score</span></div>' + Charts.lineChart(linePoints) + '</section>' +
        '<section class="card chart-card"><div class="card-head"><h3>Skill profile</h3><span>Latest attempt</span></div><div class="radar-wrap">' + Charts.radarChart(axes) + '</div></section>' +
        '<section class="card chart-card wide"><div class="card-head"><h3>Signal breakdown</h3><span>Latest attempt · higher is better</span></div>' + Charts.barChart(metrics, { labelWidth: 190 }) + '</section>' +
        '<section class="card"><div class="card-head"><h3>Gate progress</h3><span>Score &gt; 90 required</span></div><div class="gate-progress compact">' + gate.map((g) => '<div class="gate-item"><span>' + PROCEDURE_NAMES[g.procedureId] + '</span><div class="gate-bar"><div style="width:' + Math.min(100, g.best) + '%" class="' + (g.passed ? 'passed' : '') + '"></div></div><strong>' + (g.best ? Math.round(g.best) : '—') + '</strong></div>').join('') + '</div></section>' +
        '<section class="card wide"><div class="card-head"><h3>Attempt history</h3><span>Newest first</span></div><div class="table-wrap"><table class="attempt-table"><thead><tr><th>Date</th><th>Procedure</th><th>Score</th><th>Band</th><th>Time</th><th></th></tr></thead><tbody>' +
          attempts.slice().reverse().map((a) => '<tr><td>' + new Date(a.submittedAt).toLocaleDateString() + '</td><td>' + PROCEDURE_NAMES[a.procedureId] + '</td><td><strong>' + Math.round(a.performance) + '</strong></td><td><span class="band ' + bandClass(a.performance) + '">' + esc(a.label || bandLabel(a.performance)) + '</span></td><td>' + (a.features.procedure_time_sec || '—') + 's</td><td><button class="link-btn" data-detail="' + a.id + '">Details</button></td></tr>').join('') +
          '</tbody></table></div></section>' +
        '</div>' : '<div class="empty-state"><span class="empty-icon">📊</span><h3>No results yet</h3><p>' + (user.role === 'mentor' ? 'This student has not completed a simulation yet.' : 'Complete a simulation in the lab to see graphs and feedback here.') + '</p></div>') +
      '</div>';

    viewRoot.querySelectorAll('[data-detail]').forEach((btn) => btn.addEventListener('click', () => {
      const record = attempts.find((a) => a.id === btn.dataset.detail);
      if (record) showAttemptDetail(record);
    }));
  }

  function summaryCard(label, value, note) {
    return '<article class="summary-card"><span>' + label + '</span><strong>' + value + '</strong><small>' + note + '</small></article>';
  }

  function clamp(v, min, max) { return Math.max(min, Math.min(max, v)); }

  function bandLabel(score) {
    if (score > 90) return 'Excellent';
    if (score >= 80) return 'Proficient';
    if (score >= 70) return 'Developing';
    if (score >= 60) return 'Needs remediation';
    return 'Unsafe';
  }
  function bandClass(score) { return score > 90 ? 'excellent' : score >= 80 ? 'proficient' : score >= 70 ? 'developing' : 'poor'; }

  function skillAxes(features) {
    return [
      { label: 'Instrument choice', value: features.instrument_selection_accuracy_pct || 0 },
      { label: 'Depth control', value: clamp(100 - (features.depth_deviation_mm_simulated || 0) * 60 - (features.overdrill_events_simulated || 0) * 15, 0, 100) },
      { label: 'Safety', value: clamp(100 - (features.pressure_violation_events_simulated || 0) * 12 - (features.missed_anaesthesia_check_simulated || 0) * 20 - (features.high_risk_attempt || 0) * 18, 0, 100) },
      { label: 'Efficiency', value: clamp(100 - Math.max(0, (features.procedure_time_sec || 0) - 90) * 0.35 - (features.tool_changes || 0) * 2, 0, 100) },
      { label: 'Awareness', value: features.warning_ack_rate_pct || 0 },
      { label: 'Composure', value: clamp(100 - (features.hesitation_count || 0) * 12 - (features.bleeding_control_delay_sec_simulated || 0) * 2, 0, 100) }
    ];
  }

  function showAttemptDetail(record) {
    const rows = ML.FEATURE_KEYS.map((key) => {
      const info = Content.METRIC_INFO[key];
      return '<tr><td>' + info.label + '</td><td>' + (record.features[key] || 0) + info.unit + '</td><td>target ' + (info.higherBetter ? '≥ ' : '≤ ') + info.good + info.unit + '</td></tr>';
    }).join('');
    showModal('<button class="modal-close" data-modal-close>✕</button><span class="eyebrow">ATTEMPT DETAIL</span><h2>' + PROCEDURE_NAMES[record.procedureId] + ' · ' + Math.round(record.performance) + '</h2>' +
      '<div class="table-wrap"><table class="attempt-table"><thead><tr><th>Signal</th><th>Recorded</th><th>Reference</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
      (record.feedback && record.feedback.length ? '<h3>Coach notes</h3><ul class="feedback-list">' + record.feedback.map((f) => '<li>' + esc(f.message) + '</li>').join('') + '</ul>' : '') +
      '<div class="modal-actions"><button class="btn ghost" data-modal-close>Close</button></div>');
  }

  function openAddStudentModal() {
    showModal('<button class="modal-close" data-modal-close>✕</button><span class="eyebrow">MENTOR TOOLS</span><h2>Add a student</h2><p class="muted">Enter the student ID shown on their profile. They must accept your request before you can view their results.</p>' +
      '<form id="add-student-form"><label>Student ID<input name="studentId" placeholder="STU-1001" required autofocus></label><button class="btn primary wide" type="submit">Send request</button></form>');
    document.getElementById('add-student-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const user = Store.currentUser();
      const id = new FormData(e.currentTarget).get('studentId');
      const result = Store.sendRequest(user.id, id);
      if (!result.ok) { toast(result.error, 'error'); return; }
      closeModal();
      toast('Request sent to ' + id + '.', 'success');
      renderNotifications();
    });
  }

  global.addEventListener('DOMContentLoaded', init);
  global.DentalLab = { render, state };
})(window);
