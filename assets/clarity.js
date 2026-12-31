// Microsoft Clarity heatmaps, without cookies: consent is set to "denied" before Clarity loads, for every visitor.
// Runs on the live site only. Off when the browser sends Do Not Track or Global Privacy Control. Email forms are masked.
(function () {
  var me = document.currentScript, id = me && me.getAttribute("data-id");
  if (!id || location.hostname !== "eachdot.org" || navigator.globalPrivacyControl || navigator.doNotTrack === "1") return;
  window.clarity = window.clarity || function () { (window.clarity.q = window.clarity.q || []).push(arguments); };
  window.clarity("consentv2", { ad_Storage: "denied", analytics_Storage: "denied" });
  var s = document.createElement("script");
  s.async = true;
  s.src = "https://www.clarity.ms/tag/" + encodeURIComponent(id);
  document.head.appendChild(s);
})();
