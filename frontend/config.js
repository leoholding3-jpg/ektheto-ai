const localHosts = ["localhost", "127.0.0.1"];
const localFrontendUsesSeparateApi = localHosts.includes(window.location.hostname)
  && window.location.port !== "8000";
window.EKTHETO_API_BASE_URL = localHosts.includes(window.location.hostname)
  ? (localFrontendUsesSeparateApi ? "http://127.0.0.1:8000" : "")
  : "https://ektheto-api.onrender.com";
