(function () {
  "use strict";

  // Find the script tag that loaded us
  var scripts = document.getElementsByTagName("script");
  var currentScript = scripts[scripts.length - 1];
  var widgetId = currentScript.getAttribute("data-widget-id");
  var baseUrl = currentScript.src.replace("/embed/widget.js", "");

  if (!widgetId) {
    console.error("[LeadCapture] Missing data-widget-id attribute");
    return;
  }

  // Record the page load timestamp (used for bot-speed detection)
  var pageLoadTs = Date.now() / 1000;

  // Fetch widget config
  fetch(baseUrl + "/embed/" + widgetId + "/config")
    .then(function (res) {
      if (!res.ok) throw new Error("Widget not found");
      return res.json();
    })
    .then(function (config) {
      renderWidget(config);
    })
    .catch(function (err) {
      console.error("[LeadCapture] Failed to load widget:", err);
    });

  function renderWidget(config) {
    // Create overlay
    var overlay = document.createElement("div");
    overlay.id = "lc-overlay";
    overlay.style.cssText =
      "position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.5);z-index:99998;display:none;justify-content:center;align-items:center;";

    // Create widget container
    var container = document.createElement("div");
    container.id = "lc-widget";
    container.style.cssText =
      "background:#fff;border-radius:12px;padding:32px;max-width:420px;width:90%;box-shadow:0 20px 60px rgba(0,0,0,0.3);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;position:relative;";

    // Close button
    var closeBtn = document.createElement("button");
    closeBtn.textContent = "\u00D7";
    closeBtn.style.cssText =
      "position:absolute;top:12px;right:16px;background:none;border:none;font-size:24px;cursor:pointer;color:#666;";
    closeBtn.onclick = function () {
      overlay.style.display = "none";
    };
    container.appendChild(closeBtn);

    // Title
    var title = document.createElement("h2");
    title.textContent = config.title;
    title.style.cssText = "margin:0 0 8px;font-size:22px;color:#111;";
    container.appendChild(title);

    // Description
    if (config.description) {
      var desc = document.createElement("p");
      desc.textContent = config.description;
      desc.style.cssText = "margin:0 0 20px;color:#666;font-size:14px;";
      container.appendChild(desc);
    }

    // Form
    var form = document.createElement("form");
    form.id = "lc-form";

    // Create inputs for each field
    config.fields.forEach(function (field) {
      var input = document.createElement("input");
      input.type = field === "email" ? "email" : "text";
      input.name = field;
      input.placeholder = field.charAt(0).toUpperCase() + field.slice(1);
      input.required = true;
      input.style.cssText =
        "width:100%;padding:12px;margin-bottom:12px;border:1px solid #ddd;border-radius:8px;font-size:14px;box-sizing:border-box;outline:none;";
      form.appendChild(input);
    });

    // Honeypot field (hidden — bots will fill this, humans won't)
    var honeypot = document.createElement("input");
    honeypot.type = "text";
    honeypot.name = "website_url";
    honeypot.tabIndex = -1;
    honeypot.autocomplete = "off";
    honeypot.style.cssText =
      "position:absolute;left:-9999px;top:-9999px;opacity:0;height:0;width:0;";
    form.appendChild(honeypot);

    // Submit button
    var btn = document.createElement("button");
    btn.type = "submit";
    btn.textContent = config.cta;
    btn.style.cssText =
      "width:100%;padding:12px;background:" +
      config.color +
      ";color:#fff;border:none;border-radius:8px;font-size:16px;font-weight:600;cursor:pointer;";
    form.appendChild(btn);

    // Status message area
    var statusEl = document.createElement("p");
    statusEl.id = "lc-status";
    statusEl.style.cssText =
      "margin:12px 0 0;font-size:13px;text-align:center;";
    form.appendChild(statusEl);

    form.onsubmit = function (e) {
      e.preventDefault();
      btn.disabled = true;
      btn.textContent = "Sending...";
      statusEl.textContent = "";

      var data = {};
      config.fields.forEach(function (field) {
        data[field] = form.elements[field].value;
      });

      var payload = {
        widget_id: config.id,
        data: data,
        honeypot: honeypot.value,
        page_load_ts: pageLoadTs,
      };

      fetch(baseUrl + "/submissions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })
        .then(function (res) {
          if (res.status === 201) {
            statusEl.style.color = "#16a34a";
            statusEl.textContent = "Thanks! Your submission was received.";
            form.reset();
          } else if (res.status === 429) {
            statusEl.style.color = "#dc2626";
            statusEl.textContent = "Too many submissions. Please wait.";
          } else {
            return res.json().then(function (body) {
              statusEl.style.color = "#dc2626";
              statusEl.textContent = body.detail || "Something went wrong.";
            });
          }
        })
        .catch(function () {
          statusEl.style.color = "#dc2626";
          statusEl.textContent = "Network error. Please try again.";
        })
        .finally(function () {
          btn.disabled = false;
          btn.textContent = config.cta;
        });
    };

    container.appendChild(form);
    overlay.appendChild(container);
    document.body.appendChild(overlay);

    // Create the floating trigger button
    var trigger = document.createElement("button");
    trigger.id = "lc-trigger";
    trigger.textContent = config.cta;
    trigger.style.cssText =
      "position:fixed;bottom:24px;right:24px;background:" +
      config.color +
      ";color:#fff;border:none;border-radius:50px;padding:14px 28px;font-size:15px;font-weight:600;cursor:pointer;box-shadow:0 4px 16px rgba(0,0,0,0.2);z-index:99997;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;";
    trigger.onclick = function () {
      overlay.style.display = "flex";
    };
    document.body.appendChild(trigger);
  }
})();
