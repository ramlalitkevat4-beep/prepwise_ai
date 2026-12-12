document.addEventListener("DOMContentLoaded", function () {
  // Mobile sidebar drawer toggle
  const toggleBtn = document.getElementById("sidebarToggleBtn");
  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");

  if (toggleBtn && sidebar && backdrop) {
    const closeSidebar = () => {
      sidebar.classList.remove("open");
      backdrop.classList.remove("show");
    };

    toggleBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      backdrop.classList.toggle("show");
    });

    backdrop.addEventListener("click", closeSidebar);
  }

  // Auto-dismiss non-persistent alerts after 5 seconds
  const alerts = document.querySelectorAll(".pw-auto-dismiss");
  alerts.forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && bootstrap.Alert) {
        const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
        instance.close();
      } else {
        alertEl.remove();
      }
    }, 5000);
  });

  // Render Chart.js analytics if data script tag is present
  const chartDataEl = document.getElementById("pw-chart-data");
  if (chartDataEl && typeof Chart !== "undefined") {
    try {
      const data = JSON.parse(chartDataEl.textContent);
      renderPrepWiseCharts(data);
    } catch (err) {
      console.error("Failed to parse analytics chart data:", err);
    }
  }
});

function renderPrepWiseCharts(data) {
  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.color = "#64748B";

  const timeCtx = document.getElementById("performanceOverTimeChart");
  if (timeCtx && data.performance_over_time && data.performance_over_time.labels.length > 0) {
    new Chart(timeCtx, {
      type: "line",
      data: {
        labels: data.performance_over_time.labels,
        datasets: [
          {
            label: "Session Score (%)",
            data: data.performance_over_time.scores,
            borderColor: "#3657D6",
            backgroundColor: "rgba(54, 87, 214, 0.08)",
            borderWidth: 2.2,
            tension: 0.25,
            fill: true,
            pointRadius: 4,
            pointBackgroundColor: "#3657D6",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: {
            min: 0,
            max: 100,
            grid: { color: "#EEF2F6" },
          },
          x: {
            grid: { display: false },
          },
        },
      },
    });
  }

  const catCtx = document.getElementById("categoryPerformanceChart");
  if (catCtx && data.category_performance && data.category_performance.labels.length > 0) {
    new Chart(catCtx, {
      type: "bar",
      data: {
        labels: data.category_performance.labels,
        datasets: [
          {
            label: "Average Score (%)",
            data: data.category_performance.scores,
            backgroundColor: "#3657D6",
            borderRadius: 6,
            maxBarThickness: 38,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { min: 0, max: 100, grid: { color: "#EEF2F6" } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  const distCtx = document.getElementById("scoreDistributionChart");
  if (distCtx && data.score_distribution) {
    new Chart(distCtx, {
      type: "doughnut",
      data: {
        labels: data.score_distribution.labels,
        datasets: [
          {
            data: data.score_distribution.counts,
            backgroundColor: ["#D85B65", "#D99A32", "#3657D6", "#168A65"],
            borderWidth: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "66%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 12, padding: 14 },
          },
        },
      },
    });
  }

  const skillCtx = document.getElementById("skillStrengthsChart");
  if (skillCtx && data.skill_strengths && data.skill_strengths.labels.length > 0) {
    new Chart(skillCtx, {
      type: "bar",
      data: {
        labels: data.skill_strengths.labels,
        datasets: [
          {
            label: "Concept Coverage (%)",
            data: data.skill_strengths.scores,
            backgroundColor: "#8B7CF6",
            borderRadius: 6,
            maxBarThickness: 28,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { min: 0, max: 100, grid: { color: "#EEF2F6" } },
          y: { grid: { display: false } },
        },
      },
    });
  }
}
