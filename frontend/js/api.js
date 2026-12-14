/* ==========================================================================
   API 请求层：统一封装 fetch、登录态存储、错误处理
   ========================================================================== */
(function (global) {
  "use strict";

  var TOKEN_KEY = "emp_token";
  var USER_KEY = "emp_user";

  /** 登录态存储（localStorage） */
  var storage = {
    getToken: function () {
      return localStorage.getItem(TOKEN_KEY) || "";
    },
    getUser: function () {
      try {
        return JSON.parse(localStorage.getItem(USER_KEY) || "null");
      } catch (err) {
        return null;
      }
    },
    save: function (token, user) {
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_KEY, JSON.stringify(user || {}));
    },
    clear: function () {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    },
  };

  /** 业务异常：message 用于提示，data 为后端返回的字段级错误 */
  function ApiError(message, code, data) {
    var error = new Error(message);
    error.name = "ApiError";
    error.code = code;
    error.data = data;
    return error;
  }

  /**
   * 发起请求
   * @param {string} path 接口路径
   * @param {{method?:string, body?:object, auth?:boolean}} options
   */
  async function request(path, options) {
    options = options || {};
    var method = options.method || "GET";
    var headers = { Accept: "application/json" };

    if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
    }
    var token = storage.getToken();
    if (options.auth !== false && token) {
      headers.Authorization = "Bearer " + token;
    }

    var response;
    try {
      response = await fetch(path, {
        method: method,
        headers: headers,
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
      });
    } catch (err) {
      throw ApiError("网络异常，请确认后端服务已启动", -1);
    }

    var payload = null;
    try {
      payload = await response.json();
    } catch (err) {
      payload = null;
    }

    // 登录态失效：清空本地 token 并回登录页
    if (response.status === 401) {
      storage.clear();
      if (!/login\.html$/.test(location.pathname)) {
        location.replace("login.html");
      }
      throw ApiError((payload && payload.msg) || "登录已失效，请重新登录", 401);
    }

    if (!response.ok || !payload || payload.code !== 0) {
      throw ApiError(
        (payload && payload.msg) || "请求失败（HTTP " + response.status + "）",
        payload ? payload.code : response.status,
        payload ? payload.data : null
      );
    }
    return payload.data;
  }

  global.api = {
    storage: storage,
    request: request,
    get: function (path) {
      return request(path);
    },
    post: function (path, body) {
      return request(path, { method: "POST", body: body });
    },
    put: function (path, body) {
      return request(path, { method: "PUT", body: body });
    },
    del: function (path) {
      return request(path, { method: "DELETE" });
    },
  };
})(window);
