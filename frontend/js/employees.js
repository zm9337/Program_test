/* ==========================================================================
   员工列表页：搜索 / 筛选 / 分页 / 新增 / 编辑 / 删除
   ========================================================================== */
(function () {
  "use strict";

  if (!ui.requireLogin()) return;
  ui.renderUser();

  var PAGE_SIZE = 10;
  var state = { page: 1, name: "", department: "", status: "" };
  var currentItems = {};
  var editingId = null;

  var $ = function (id) {
    return document.getElementById(id);
  };

  var form = $("employeeForm");
  var modalMask = $("modalMask");
  var tableBody = $("tableBody");
  var tableWrap = $("tableWrap");
  var emptyState = $("emptyState");
  var pagination = $("pagination");
  var saveBtn = $("saveBtn");

  // ------------------------------------------------------------- 列表加载 --
  async function loadList() {
    var params = new URLSearchParams();
    params.set("page", state.page);
    params.set("page_size", PAGE_SIZE);
    if (state.name) params.set("name", state.name);
    if (state.department) params.set("department", state.department);
    if (state.status) params.set("status", state.status);

    tableBody.innerHTML =
      '<tr><td colspan="8" class="cell-muted" style="text-align:center;padding:40px">加载中…</td></tr>';
    tableWrap.hidden = false;
    emptyState.hidden = true;

    try {
      var data = await api.get("/api/employees?" + params.toString());
      renderTable(data.items);
      renderPagination(data);
    } catch (err) {
      tableWrap.hidden = true;
      emptyState.hidden = false;
      emptyState.innerHTML = "<strong>加载失败</strong>" + ui.escapeHtml(err.message);
      ui.toast(err.message, "error");
    }
  }

  function renderTable(items) {
    currentItems = {};
    if (!items.length) {
      tableWrap.hidden = true;
      emptyState.hidden = false;
      emptyState.innerHTML = "<strong>没有找到员工</strong>换个关键词或清空筛选条件试试";
      tableBody.innerHTML = "";
      return;
    }

    tableWrap.hidden = false;
    emptyState.hidden = true;

    tableBody.innerHTML = items
      .map(function (item) {
        currentItems[item.id] = item;
        var statusClass = item.status === "在职" ? "tag-active" : "tag-left";
        return (
          "<tr>" +
          '<td class="cell-muted">' +
          ui.escapeHtml(item.emp_no) +
          "</td>" +
          '<td class="cell-name">' +
          ui.escapeHtml(item.name) +
          "</td>" +
          '<td><span class="tag tag-dept">' +
          ui.escapeHtml(item.department) +
          "</span></td>" +
          "<td>" +
          ui.escapeHtml(item.position) +
          "</td>" +
          '<td class="cell-muted">' +
          ui.escapeHtml(item.phone) +
          "</td>" +
          '<td class="cell-muted">' +
          ui.escapeHtml(item.hire_date) +
          "</td>" +
          '<td><span class="tag ' +
          statusClass +
          '">' +
          ui.escapeHtml(item.status) +
          "</span></td>" +
          '<td><div class="cell-actions">' +
          '<button class="btn btn-sm" data-action="edit" data-id="' +
          item.id +
          '">编辑</button>' +
          '<button class="btn btn-sm btn-danger" data-action="delete" data-id="' +
          item.id +
          '">删除</button>' +
          "</div></td></tr>"
        );
      })
      .join("");
  }

  function renderPagination(data) {
    var pages = data.pages || 0;
    var html =
      '<span class="info">共 ' +
      data.total +
      " 条记录，第 " +
      data.page +
      " / " +
      (pages || 1) +
      " 页</span>";
    html +=
      '<button class="page-btn" data-page="' +
      (data.page - 1) +
      '"' +
      (data.page <= 1 ? " disabled" : "") +
      ">上一页</button>";

    var start = Math.max(1, data.page - 2);
    var end = Math.min(pages, start + 4);
    start = Math.max(1, Math.min(start, end - 4));
    for (var p = start; p <= end; p++) {
      html +=
        '<button class="page-btn' +
        (p === data.page ? " active" : "") +
        '" data-page="' +
        p +
        '">' +
        p +
        "</button>";
    }
    html +=
      '<button class="page-btn" data-page="' +
      (data.page + 1) +
      '"' +
      (data.page >= pages ? " disabled" : "") +
      ">下一页</button>";

    pagination.innerHTML = html;
  }

  // --------------------------------------------------------------- 部门 -- //
  async function loadDepartments() {
    try {
      var departments = await api.get("/api/departments");
      var filter = $("deptFilter");
      var options = departments
        .map(function (name) {
          return '<option value="' + ui.escapeHtml(name) + '">' + ui.escapeHtml(name) + "</option>";
        })
        .join("");
      filter.innerHTML = '<option value="">全部部门</option>' + options;
      $("deptOptions").innerHTML = options;
    } catch (err) {
      ui.toast("部门列表加载失败：" + err.message, "error");
    }
  }

  // --------------------------------------------------------------- 弹窗 -- //
  var FIELDS = [
    "f_emp_no",
    "f_name",
    "f_department",
    "f_position",
    "f_phone",
    "f_hire_date",
    "f_status",
  ];

  var RULES = {
    f_emp_no: function (value) {
      return /^[A-Za-z0-9_-]{2,20}$/.test(value) ? "" : "工号为 2-20 位字母、数字、- 或 _";
    },
    f_name: function (value) {
      return value.trim() ? "" : "请输入姓名";
    },
    f_department: function (value) {
      return value.trim() ? "" : "请输入部门";
    },
    f_position: function (value) {
      return value.trim() ? "" : "请输入职位";
    },
    f_phone: function (value) {
      return /^1\d{10}$/.test(value) ? "" : "手机号需为 11 位数字，且以 1 开头";
    },
    f_hire_date: function (value) {
      if (!value) return "请选择入职日期";
      if (value > ui.today()) return "入职日期不能晚于今天";
      return "";
    },
  };

  function errorNodeId(fieldId) {
    return "e_" + fieldId.slice(2);
  }

  function setFieldError(fieldId, message) {
    var input = $(fieldId);
    var node = $(errorNodeId(fieldId));
    if (input) input.classList.toggle("invalid", Boolean(message));
    if (node) node.textContent = message || "";
  }

  function clearErrors() {
    FIELDS.forEach(function (fieldId) {
      setFieldError(fieldId, "");
    });
  }

  function valueOf(fieldId) {
    return ($(fieldId).value || "").trim();
  }

  function openModal(employee) {
    editingId = employee ? employee.id : null;
    $("modalTitle").textContent = employee ? "编辑员工「" + employee.name + "」" : "新增员工";
    $("modalTip").textContent = employee
      ? "修改后点击保存生效，工号不可与他人重复"
      : "带 * 的为必填项，工号不可重复";

    form.reset();
    clearErrors();
    $("f_hire_date").max = ui.today();

    $("f_emp_no").value = employee ? employee.emp_no : "";
    $("f_name").value = employee ? employee.name : "";
    $("f_department").value = employee ? employee.department : "";
    $("f_position").value = employee ? employee.position : "";
    $("f_phone").value = employee ? employee.phone : "";
    $("f_hire_date").value = employee ? employee.hire_date : ui.today();
    $("f_status").value = employee ? employee.status : "在职";

    modalMask.classList.add("open");
    setTimeout(function () {
      $("f_name").focus();
    }, 40);
  }

  function closeModal() {
    modalMask.classList.remove("open");
    editingId = null;
    saveBtn.disabled = false;
    saveBtn.textContent = "保存";
  }

  function collectPayload() {
    return {
      emp_no: valueOf("f_emp_no"),
      name: valueOf("f_name"),
      department: valueOf("f_department"),
      position: valueOf("f_position"),
      phone: valueOf("f_phone"),
      hire_date: valueOf("f_hire_date"),
      status: $("f_status").value,
    };
  }

  function validateAll() {
    var valid = true;
    FIELDS.forEach(function (fieldId) {
      if (!RULES[fieldId]) return;
      var message = RULES[fieldId](valueOf(fieldId));
      if (message) valid = false;
      setFieldError(fieldId, message);
    });
    return valid;
  }

  /** 把后端 422 的字段级错误映射到表单项 */
  function applyServerErrors(details) {
    if (!Array.isArray(details)) return false;
    var applied = false;
    details.forEach(function (detail) {
      var field = String(detail.field || "").split(".").pop();
      var input = $("f_" + field);
      if (input) {
        setFieldError("f_" + field, detail.message || "参数不合法");
        applied = true;
      }
    });
    return applied;
  }

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    if (!validateAll()) {
      ui.toast("请先修正表单中的错误", "error");
      return;
    }

    var payload = collectPayload();
    saveBtn.disabled = true;
    saveBtn.textContent = "保存中…";

    try {
      if (editingId) {
        await api.put("/api/employees/" + editingId, payload);
        ui.toast("修改成功", "success");
      } else {
        await api.post("/api/employees", payload);
        ui.toast("新增成功", "success");
        state.page = 1;
      }
      closeModal();
      loadList();
      loadDepartments();
    } catch (err) {
      saveBtn.disabled = false;
      saveBtn.textContent = "保存";
      if (!applyServerErrors(err.data)) {
        ui.toast(err.message, "error");
      } else {
        ui.toast("保存失败：" + err.message, "error");
      }
    }
  });

  // ------------------------------------------------------------- 事件绑定 --
  $("addBtn").addEventListener("click", function () {
    openModal(null);
  });

  $("cancelBtn").addEventListener("click", closeModal);

  $("modalClose").addEventListener("click", closeModal);

  modalMask.addEventListener("click", function (event) {
    if (event.target === modalMask) closeModal();
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && modalMask.classList.contains("open")) closeModal();
  });

  FIELDS.forEach(function (fieldId) {
    var input = $(fieldId);
    if (!input) return;
    input.addEventListener("input", function () {
      if (RULES[fieldId]) setFieldError(fieldId, RULES[fieldId](valueOf(fieldId)));
      else input.classList.remove("invalid");
    });
  });

  // 姓名搜索（防抖）
  var searchTimer = null;
  $("searchInput").addEventListener("input", function (event) {
    var keyword = event.target.value.trim();
    clearTimeout(searchTimer);
    searchTimer = setTimeout(function () {
      state.name = keyword;
      state.page = 1;
      loadList();
    }, 300);
  });

  $("deptFilter").addEventListener("change", function (event) {
    state.department = event.target.value;
    state.page = 1;
    loadList();
  });

  $("statusFilter").addEventListener("change", function (event) {
    state.status = event.target.value;
    state.page = 1;
    loadList();
  });

  $("resetBtn").addEventListener("click", function () {
    $("searchInput").value = "";
    $("deptFilter").value = "";
    $("statusFilter").value = "";
    state = { page: 1, name: "", department: "", status: "" };
    loadList();
  });

  // 表格内的编辑 / 删除
  tableBody.addEventListener("click", async function (event) {
    var button = event.target.closest("button[data-action]");
    if (!button) return;

    var id = Number(button.getAttribute("data-id"));
    var employee = currentItems[id];
    if (!employee) return;

    if (button.getAttribute("data-action") === "edit") {
      openModal(employee);
      return;
    }

    var confirmed = await ui.confirm(
      "确定删除员工「" + employee.name + "（" + employee.emp_no + "）」吗？删除后不可恢复。"
    );
    if (!confirmed) return;

    try {
      await api.del("/api/employees/" + id);
      ui.toast("删除成功", "success");
      // 当前页只剩最后一条时回到上一页
      if (Object.keys(currentItems).length === 1 && state.page > 1) {
        state.page -= 1;
      }
      loadList();
      loadDepartments();
    } catch (err) {
      ui.toast(err.message, "error");
    }
  });

  // 分页
  pagination.addEventListener("click", function (event) {
    var button = event.target.closest("button[data-page]");
    if (!button || button.disabled) return;
    var page = Number(button.getAttribute("data-page"));
    if (!page || page === state.page) return;
    state.page = page;
    loadList();
  });

  // ------------------------------------------------------------- 初始化 -- //
  loadDepartments();
  loadList();
})();
