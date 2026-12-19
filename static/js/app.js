/*
 * Клиентские сценарии веб-сервиса: мобильное меню, закрытие сообщений,
 * подтверждение действий, полосы воронки, график продаж и перетаскивание сделок.
 * Автор: Зияфутдинова А.А.
 */
(function () {
  "use strict";

  // Значение CSRF-токена для AJAX-запросов (берётся из скрытого поля формы)
  function csrfToken() {
    var el = document.querySelector("input[name=csrfmiddlewaretoken]");
    return el ? el.value : "";
  }

  // Открытие и закрытие меню на смартфоне
  document.querySelectorAll("[data-toggle=menu]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.getElementById("menu").classList.toggle("open");
    });
  });

  // Закрытие всплывающих сообщений
  document.querySelectorAll("[data-close]").forEach(function (btn) {
    btn.addEventListener("click", function () { btn.parentElement.remove(); });
  });

  // Подтверждение необратимых действий
  document.querySelectorAll("[data-confirm]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      if (!window.confirm(btn.dataset.confirm)) { e.preventDefault(); }
    });
  });

  // Ширина полос воронки пропорционально числу сделок
  document.querySelectorAll(".bar").forEach(function (bar) {
    var max = parseFloat(bar.dataset.max) || 1;
    var value = parseFloat(bar.dataset.value) || 0;
    requestAnimationFrame(function () { bar.style.width = Math.max(2, value * 100 / max) + "%"; });
  });

  // Диалоговое окно для ввода причины отказа; возвращает Promise со строкой причины
  function askReason() {
    var dialog = document.getElementById("lost-dialog");
    return new Promise(function (resolve) {
      if (!dialog || !dialog.showModal) { resolve(window.prompt("Причина отказа") || ""); return; }
      dialog.showModal();
      dialog.addEventListener("close", function handler() {
        dialog.removeEventListener("close", handler);
        if (dialog.returnValue !== "ok") { resolve(null); return; }
        var reason = dialog.querySelector("[name=reason]").value;
        var comment = dialog.querySelector("[name=comment]").value;
        resolve(comment ? reason + ": " + comment : reason);
      });
    });
  }

  // В карточке сделки: перевод в «Отказ» требует указать причину
  document.querySelectorAll("button[data-need-reason]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      var form = btn.closest("form");
      askReason().then(function (reason) {
        if (!reason) { return; }
        var input = document.createElement("input");
        input.type = "hidden"; input.name = "reason"; input.value = reason;
        form.appendChild(input);
        form.submit();
      });
    });
  });

  // Канбан-доска: перетаскивание карточек сделок между этапами
  var board = document.querySelector(".board");
  if (board) {
    var dragged = null;
    board.querySelectorAll(".deal").forEach(function (card) {
      card.addEventListener("dragstart", function () { dragged = card; card.style.opacity = ".5"; });
      card.addEventListener("dragend", function () { card.style.opacity = ""; });
    });
    board.querySelectorAll(".board__col").forEach(function (col) {
      col.addEventListener("dragover", function (e) { e.preventDefault(); col.classList.add("drop"); });
      col.addEventListener("dragleave", function () { col.classList.remove("drop"); });
      col.addEventListener("drop", function (e) {
        e.preventDefault();
        col.classList.remove("drop");
        if (!dragged || dragged.parentElement === col) { return; }
        var send = function (reason) {
          var body = new FormData();
          body.append("stage", col.dataset.stage);
          if (reason) { body.append("reason", reason); }
          var url = board.dataset.moveUrl.replace("/0/", "/" + dragged.dataset.deal + "/");
          fetch(url, { method: "POST", body: body,
            headers: { "X-CSRFToken": csrfToken(), "X-Requested-With": "XMLHttpRequest" } })
            .then(function (r) { return r.json(); })
            .then(function (data) { if (data.ok) { col.appendChild(dragged); } });
        };
        if (col.dataset.lost) {
          askReason().then(function (reason) { if (reason) { send(reason); } });
        } else { send(""); }
      });
    });
  }

  // Простой столбчатый график продаж по месяцам на canvas (без внешних библиотек)
  var chart = document.getElementById("chart");
  if (chart && chart.dataset.values) {
    var labels = chart.dataset.labels.split(",");
    var values = chart.dataset.values.split(",").map(Number);
    var ctx = chart.getContext("2d");
    chart.width = chart.parentElement.clientWidth;
    var w = chart.width, h = chart.height, pad = 30;
    var max = Math.max.apply(null, values) || 1;
    var step = (w - pad * 2) / values.length;
    ctx.font = "12px Segoe UI, Arial";
    values.forEach(function (v, i) {
      var bh = (h - pad * 2) * v / max;
      ctx.fillStyle = "#8a1538";
      ctx.fillRect(pad + i * step + step * 0.15, h - pad - bh, step * 0.7, bh);
      ctx.fillStyle = "#1f2430";
      ctx.fillText(labels[i], pad + i * step + step * 0.15, h - 10);
      ctx.fillText(Math.round(v / 1000) + " тыс.", pad + i * step + step * 0.15, h - pad - bh - 4);
    });
  }
})();
