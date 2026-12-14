/* ==========================================================================
   通用 UI 工具：登录守卫、顶栏用户、Toast 提示、确认弹窗、格式化
   ========================================================================== */
(function (global) {
  "use strict";

  /** 未登录直接跳回登录页 */
  function requireLogin() {
    if (!api.storage.getToken()) {
      location.replace("login.html");
      return false;
    }
    return true;
  }

  /** 渲染顶栏用户信息并绑定退出登录 */
  function renderUser() {
    var user = api.storage.getUser() || {};
    var displayName = user.display_name || user.username || "管理员";
    var nameNode = document.getElementById("userName");
    var avatarNode = document.getElementById("userAvatar");
    if (nameNode) nameNode.textContent = displayName;
    if (avatarNode) avatarNode.textContent = displayName.slice(0, 1).toUpperCase();

    var logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", async function () {
        try {
          await api.post("/api/auth/logout");
        } catch (err) {
          /* 退出失败也要清本地登录态 */
        }
        api.storage.clear();
        location.replace("login.html");
      });
    }
  }

  /** 轻提示 */
  function toast(message, type) {
    var stack = document.querySelector(".toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "toast-stack";
      document.body.appendChild(stack);
    }
    var node = document.createElement("div");
    node.className = "toast" + (type ? " " + type : "");
    node.textContent = message;
    stack.appendChild(node);
    setTimeout(function () {
      node.style.opacity = "0";
      node.style.transform = "translateX(16px)";
      node.style.transition = "all .2s ease";
      setTimeout(function () {
        node.remove();
      }, 220);
    }, 2600);
  }

  /** 自定义确认框，返回 Promise<boolean> */
  function confirmDialog(message, options) {
    options = options || {};
    return new Promise(function (resolve) {
      var mask = document.createElement("div");
      mask.className = "modal-mask open";
      mask.innerHTML =
        '<div class="modal" style="max-width:420px">' +
        '<div class="modal-head"><h3>' +
        escapeHtml(options.title || "请确认") +
        "</h3></div>" +
        '<div class="modal-body"><p class="confirm-text">' +
        escapeHtml(message) +
        "</p></div>" +
        '<div class="modal-foot">' +
        '<button class="btn" data-act="cancel">取消</button>' +
        '<button class="btn ' +
        (options.danger === false ? "btn-primary" : "btn-danger") +
        '" data-act="ok">' +
        escapeHtml(options.okText || "确认删除") +
        "</button></div></div>";

      document.body.appendChild(mask);

      function close(result) {
        mask.remove();
        resolve(result);
      }
      mask.addEventListener("click", function (event) {
        var action = event.target.getAttribute("data-act");
        if (action === "ok") close(true);
        else if (action === "cancel" || event.target === mask) close(false);
      });
    });
  }

  /** HTML 转义，避免 XSS */
  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /** 今天（YYYY-MM-DD），用于日期比较与限制 */
  function today() {
    var now = new Date();
    var month = String(now.getMonth() + 1).padStart(2, "0");
    var day = String(now.getDate()).padStart(2, "0");
    return now.getFullYear() + "-" + month + "-" + day;
  }

  global.ui = {
    requireLogin: requireLogin,
    renderUser: renderUser,
    toast: toast,
    confirm: confirmDialog,
    escapeHtml: escapeHtml,
    today: today,
  };
})(window);
