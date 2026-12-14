/* ==========================================================================
   登录页逻辑
   ========================================================================== */
(function () {
  "use strict";

  // 已登录则直接进入员工列表
  if (api.storage.getToken()) {
    location.replace("index.html");
    return;
  }

  var form = document.getElementById("loginForm");
  var usernameInput = document.getElementById("username");
  var passwordInput = document.getElementById("password");
  var usernameError = document.getElementById("usernameError");
  var passwordError = document.getElementById("passwordError");
  var submitBtn = document.getElementById("submitBtn");

  function setError(input, errorNode, message) {
    input.classList.toggle("invalid", Boolean(message));
    errorNode.textContent = message || "";
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();

    var username = usernameInput.value.trim();
    var password = passwordInput.value;
    var valid = true;

    if (!username) {
      setError(usernameInput, usernameError, "请输入账号");
      valid = false;
    } else {
      setError(usernameInput, usernameError, "");
    }
    if (!password) {
      setError(passwordInput, passwordError, "请输入密码");
      valid = false;
    } else {
      setError(passwordInput, passwordError, "");
    }
    if (!valid) return;

    submitBtn.disabled = true;
    submitBtn.textContent = "登录中…";
    try {
      var data = await api.request("/api/auth/login", {
        method: "POST",
        body: { username: username, password: password },
        auth: false,
      });
      api.storage.save(data.token, {
        username: data.username,
        display_name: data.display_name,
      });
      location.replace("index.html");
    } catch (err) {
      setError(passwordInput, passwordError, err.message || "登录失败");
      ui.toast(err.message || "登录失败", "error");
      submitBtn.disabled = false;
      submitBtn.textContent = "登录";
    }
  });

  // 输入时清除错误提示
  [usernameInput, passwordInput].forEach(function (input) {
    input.addEventListener("input", function () {
      input.classList.remove("invalid");
      var node = input === usernameInput ? usernameError : passwordError;
      node.textContent = "";
    });
  });
})();
