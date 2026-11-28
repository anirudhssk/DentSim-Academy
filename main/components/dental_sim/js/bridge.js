/* Bridge between the Three.js lab and Streamlit's component protocol. */
(function () {
  'use strict';

  var started = false;
  var currentRun = null;

  function post(type, payload) {
    window.parent.postMessage(
      Object.assign({ isStreamlitMessage: true, type: type }, payload || {}),
      '*'
    );
  }

  function postValue(value) {
    post('streamlit:setComponentValue', { value: value, dataType: 'json' });
  }

  function setHeight(height) {
    post('streamlit:setFrameHeight', { height: height });
  }

  function refreshHeight() {
    setHeight(Math.max(852, Math.min(2600, document.body.scrollHeight + 8)));
  }

  post('streamlit:componentReady', { apiVersion: 1 });
  setHeight(852);
  window.addEventListener('resize', refreshHeight);
  window.setTimeout(refreshHeight, 350);
  window.setTimeout(refreshHeight, 1100);

  window.addEventListener('message', function (event) {
    var data = event.data;
    if (!data || data.type !== 'streamlit:render') return;
    setHeight(852);
    if (started) return;

    var args = data.args || {};
    var mount = document.getElementById('sim-root');
    if (!args.procedure || !mount) return;
    started = true;
    currentRun = args.run_id;

    try {
      window.__dentalSim = window.DentalSim.open({
        mount: mount,
        procedureId: args.procedure,
        onExit: function () {
          postValue({ type: 'exit', run_id: currentRun });
        },
        onComplete: function (result) {
          postValue({
            type: 'complete',
            run_id: currentRun,
            procedure: result.procedureId,
            features: result.features,
            steps: result.steps,
            durationSec: result.durationSec
          });
        }
      });
    } catch (error) {
      mount.innerHTML =
        '<div style="padding:40px;color:#ffc7c7;font-family:Segoe UI,sans-serif">' +
        '<h3>The 3D lab could not start</h3><p>' + String(error && error.message ? error.message : error) + '</p></div>';
      postValue({ type: 'error', run_id: currentRun, message: String(error) });
    }
  });
})();
