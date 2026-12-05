/* Ilm Phase 2 - one shared script.
 * Handles: mobile nav, autosubmit filters, field error states,
 * client-side form validation (sign up / sign in), and password toggle.
 */
(function () {
  "use strict";

  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".nav-toggle");

  if (header && toggle) {
    var closeMenu = function (returnFocus) {
      header.classList.remove("nav-open");
      toggle.setAttribute("aria-expanded", "false");
      if (returnFocus) toggle.focus();
    };

    toggle.addEventListener("click", function () {
      var open = header.classList.toggle("nav-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && header.classList.contains("nav-open")) {
        closeMenu(true);
      }
    });

    document.addEventListener("click", function (event) {
      if (!header.classList.contains("nav-open")) return;
      if (!header.contains(event.target)) closeMenu(false);
    });
  }

  document.querySelectorAll("[data-autosubmit]").forEach(function (select) {
    select.addEventListener("change", function () {
      if (select.form) select.form.submit();
    });
  });

  document.querySelectorAll(".form-field.has-error").forEach(function (field) {
    var input = field.querySelector("input, select, textarea");
    if (input) input.setAttribute("aria-invalid", "true");
  });

  /* ---------- helpers ---------- */
  function q(id) { return document.getElementById(id); }
  function fieldWrap(input) { return input ? input.closest(".form-field") : null; }

  function showError(input, message) {
    if (!input) return;
    var wrap = fieldWrap(input);
    if (!wrap) return;
    wrap.classList.add("has-error");
    input.setAttribute("aria-invalid", "true");
    var err = wrap.querySelector(".error-text.js-error");
    if (!err) {
      err = document.createElement("p");
      err.className = "error-text js-error";
      err.id = input.id + "-js-error";
      err.setAttribute("role", "alert");
      wrap.appendChild(err);
    }
    err.textContent = message;
  }

  function clearError(input) {
    if (!input) return;
    var wrap = fieldWrap(input);
    if (!wrap) return;
    input.removeAttribute("aria-invalid");
    var err = wrap.querySelector(".error-text.js-error");
    if (err) err.remove();
    // keep server-side has-error visible only if server rendered an error-text without js-error
    if (!wrap.querySelector(".error-text:not(.js-error)")) {
      wrap.classList.remove("has-error");
    }
  }

  function isEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(String(value || "").trim());
  }

  /* ---------- password visibility toggle (DOM interaction) ---------- */
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    var wrap = fieldWrap(input);
    if (!wrap || wrap.querySelector(".pass-toggle")) return;
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pass-toggle";
    btn.textContent = "Show";
    btn.setAttribute("aria-label", "Show password");
    btn.style.marginTop = "6px";
    btn.style.fontSize = "12px";
    btn.style.fontWeight = "600";
    btn.style.color = "var(--teal-deep)";
    btn.style.background = "none";
    btn.style.border = "none";
    btn.style.padding = "0";
    btn.style.cursor = "pointer";
    btn.style.textDecoration = "underline";
    btn.style.textUnderlineOffset = "3px";
    btn.addEventListener("click", function () {
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
    input.insertAdjacentElement("afterend", btn);
  });

  /* ---------- sign up validation ---------- */
  var signupForm = document.querySelector('form.auth-form[action=""], form.auth-form:not([action])');
  // Detect signup by presence of id_full_name
  var nameInput = q("id_full_name");
  var emailInput = q("id_email");
  var goalInput = q("id_weekly_goal");
  var pass1 = q("id_password1");
  var pass2 = q("id_password2");
  var terms = q("id_terms");

  function validateName() {
    if (!nameInput) return true;
    var v = nameInput.value.trim();
    if (!v) { showError(nameInput, "Please enter your full name."); return false; }
    if (v.length < 2) { showError(nameInput, "Your name needs at least two characters."); return false; }
    clearError(nameInput); return true;
  }
  function validateEmail() {
    if (!emailInput) return true;
    var v = emailInput.value.trim();
    if (!v) { showError(emailInput, "Please enter your email address."); return false; }
    if (!isEmail(v)) { showError(emailInput, "Enter a valid email like name@example.com."); return false; }
    clearError(emailInput); return true;
  }
  function validateGoal() {
    if (!goalInput) return true;
    var raw = goalInput.value.trim();
    var n = Number(raw);
    if (!raw) { showError(goalInput, "Please set a weekly goal."); return false; }
    if (!Number.isInteger(n) || n < 1 || n > 40) { showError(goalInput, "Enter a whole number from 1 to 40."); return false; }
    clearError(goalInput); return true;
  }
  function validatePass1() {
    if (!pass1) return true;
    var v = pass1.value;
    if (!v) { showError(pass1, "Please choose a password."); return false; }
    if (v.length < 8) { showError(pass1, "Use at least 8 characters."); return false; }
    if (!/[A-Za-z]/.test(v) || !/\d/.test(v)) { showError(pass1, "Include at least one letter and one number."); return false; }
    clearError(pass1); return true;
  }
  function validatePass2() {
    if (!pass2) return true;
    var v = pass2.value;
    if (!v) { showError(pass2, "Please repeat your password."); return false; }
    if (pass1 && v !== pass1.value) { showError(pass2, "The two passwords do not match."); return false; }
    clearError(pass2); return true;
  }
  function validateTerms() {
    if (!terms) return true;
    if (!terms.checked) { showError(terms, "Please accept the terms to continue."); return false; }
    clearError(terms); return true;
  }

  if (nameInput) nameInput.addEventListener("blur", validateName);
  if (emailInput) emailInput.addEventListener("blur", validateEmail);
  if (goalInput) { goalInput.addEventListener("blur", validateGoal); goalInput.addEventListener("input", function(){ if (fieldWrap(goalInput).classList.contains("has-error")) validateGoal(); }); }
  if (pass1) pass1.addEventListener("blur", validatePass1);
  if (pass2) { pass2.addEventListener("blur", validatePass2); pass2.addEventListener("input", function(){ if (pass1 && pass2.value === pass1.value) clearError(pass2); }); }
  if (terms) terms.addEventListener("change", validateTerms);

  // Attach to the form that contains signup/login fields.
  var authForms = document.querySelectorAll("form.auth-form");
  authForms.forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var ok = true;
      // signup form
      if (form.querySelector("#id_full_name")) {
        if (!validateName()) ok = false;
        if (!validateEmail()) ok = false;
        if (!validateGoal()) ok = false;
        if (!validatePass1()) ok = false;
        if (!validatePass2()) ok = false;
        if (!validateTerms()) ok = false;
      } else if (form.querySelector("#id_username") || form.querySelector("#id_password")) {
        // login form
        var u = form.querySelector("#id_username");
        var p = form.querySelector("#id_password");
        if (u) {
          var uv = u.value.trim();
          if (!uv) { showError(u, "Please enter your email address."); ok = false; }
          else if (!isEmail(uv)) { showError(u, "Enter a valid email like name@example.com."); ok = false; }
          else clearError(u);
        }
        if (p) {
          if (!p.value) { showError(p, "Please enter your password."); ok = false; }
          else if (p.value.length < 8) { showError(p, "Password must be at least 8 characters."); ok = false; }
          else clearError(p);
        }
      }
      if (!ok) {
        event.preventDefault();
        var firstInvalid = form.querySelector("[aria-invalid='true']");
        if (firstInvalid) firstInvalid.focus();
      }
    });
  });

  // Login blur validation
  var loginUser = q("id_username");
  var loginPass = q("id_password");
  if (loginUser && !nameInput) {
    loginUser.addEventListener("blur", function () {
      var v = loginUser.value.trim();
      if (!v) showError(loginUser, "Please enter your email address.");
      else if (!isEmail(v)) showError(loginUser, "Enter a valid email like name@example.com.");
      else clearError(loginUser);
    });
  }
  if (loginPass && !nameInput) {
    loginPass.addEventListener("blur", function () {
      if (!loginPass.value) showError(loginPass, "Please enter your password.");
      else if (loginPass.value.length < 8) showError(loginPass, "Password must be at least 8 characters.");
      else clearError(loginPass);
    });
  }

  /* ---------- live result count hint for catalog filters (DOM interaction) ---------- */
  var catalogSearch = q("catalog-q");
  var resultCount = document.querySelector(".results-count");
  if (catalogSearch && resultCount) {
    var baseText = resultCount.textContent.trim();
    var hint = document.createElement("p");
    hint.className = "results-note";
    hint.id = "catalog-live-hint";
    hint.setAttribute("aria-live", "polite");
    hint.style.marginTop = "6px";
    catalogSearch.addEventListener("input", function () {
      var v = catalogSearch.value.trim();
      hint.textContent = v ? "Press Apply filters to search for \"" + v + "\"." : "";
      if (!hint.isConnected) resultCount.insertAdjacentElement("afterend", hint);
    });
  }
})();
