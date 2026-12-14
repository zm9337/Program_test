/* ==========================================================================
   部门统计页：汇总卡片 + 纯 CSS 柱状图 + 明细表格
   ========================================================================== */
(function () {
  "use strict";

  if (!ui.requireLogin()) return;
  ui.renderUser();

  var $ = function (id) {
    return document.getElementById(id);
  };

  async function loadStats() {
    try {
      var data = await api.get("/api/stats/departments");
      renderCards(data);
      renderChart(data.departments);
      renderTable(data.departments);
    } catch (err) {
      $("chart").innerHTML =
        '<p class="cell-muted" style="padding:16px 0">加载失败：' + ui.escapeHtml(err.message) + "</p>";
      ui.toast(err.message, "error");
    }
  }

  function renderCards(data) {
    $("totalEmployees").textContent = data.total_employees;
    $("activeEmployees").textContent = data.active_employees;
    $("departmentCount").textContent = data.department_count;
    var rate = data.total_employees
      ? Math.round((data.active_employees / data.total_employees) * 100)
      : 0;
    $("activeRate").textContent = "在职率 " + rate + "%";
  }

  function renderChart(departments) {
    if (!departments.length) {
      $("chart").innerHTML = '<p class="cell-muted" style="padding:16px 0">暂无部门数据</p>';
      return;
    }
    var max = Math.max.apply(
      null,
      departments.map(function (item) {
        return item.headcount;
      })
    );

    $("chart").innerHTML = departments
      .map(function (item) {
        var width = max ? Math.max((item.headcount / max) * 100, 4) : 0;
        return (
          '<div class="chart-row">' +
          '<span class="chart-name" title="' +
          ui.escapeHtml(item.department) +
          '">' +
          ui.escapeHtml(item.department) +
          "</span>" +
          '<span class="chart-track"><span class="chart-bar" style="width:' +
          width.toFixed(1) +
          '%"></span></span>' +
          '<span class="chart-value"><b>' +
          item.headcount +
          "</b> 人</span>" +
          "</div>"
        );
      })
      .join("");
  }

  function renderTable(departments) {
    if (!departments.length) {
      $("statTableBody").innerHTML =
        '<tr><td colspan="5" class="cell-muted" style="text-align:center;padding:32px">暂无数据</td></tr>';
      return;
    }
    $("statTableBody").innerHTML = departments
      .map(function (item) {
        return (
          "<tr>" +
          '<td class="cell-name">' +
          ui.escapeHtml(item.department) +
          "</td>" +
          "<td>" +
          item.headcount +
          " 人</td>" +
          "<td>" +
          item.active_count +
          " 人</td>" +
          '<td class="cell-muted">' +
          item.avg_years.toFixed(1) +
          " 年</td>" +
          "<td>" +
          barCell(item.avg_years) +
          "</td></tr>"
        );
      })
      .join("");
  }

  /** 入职时长的小进度条（最长按 8 年计） */
  function barCell(years) {
    var width = Math.min((years / 8) * 100, 100);
    return (
      '<span class="chart-track" style="display:inline-block;width:120px;height:8px;vertical-align:middle">' +
      '<span class="chart-bar" style="display:block;width:' +
      width.toFixed(1) +
      '%;height:100%"></span></span>'
    );
  }

  loadStats();
})();
