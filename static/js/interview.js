document.addEventListener("DOMContentLoaded", function () {
  const answerInput = document.getElementById("userAnswerInput");
  const wordCountEl = document.getElementById("answerWordCount");
  const charCountEl = document.getElementById("answerCharCount");
  const saveAjaxBtn = document.getElementById("saveAnswerAjaxBtn");
  const saveStatusBadge = document.getElementById("saveStatusBadge");
  const workspaceForm = document.getElementById("workspaceForm");

  function updateCounts() {
    if (!answerInput || !wordCountEl || !charCountEl) return;
    const text = answerInput.value.trim();
    const words = text ? text.split(/\s+/).length : 0;
    wordCountEl.textContent = words;
    charCountEl.textContent = answerInput.value.length;
  }

  if (answerInput) {
    updateCounts();
    answerInput.addEventListener("input", () => {
      updateCounts();
      if (saveStatusBadge) {
        saveStatusBadge.textContent = "Unsaved edits";
        saveStatusBadge.className = "pw-badge pw-badge-warning";
      }
    });
  }

  if (saveAjaxBtn && workspaceForm && answerInput) {
    saveAjaxBtn.addEventListener("click", async () => {
      const csrfTokenInput = workspaceForm.querySelector('input[name="csrfmiddlewaretoken"]');
      const csrfToken = csrfTokenInput ? csrfTokenInput.value : "";

      saveAjaxBtn.disabled = true;
      const originalHtml = saveAjaxBtn.innerHTML;
      saveAjaxBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Saving...';

      try {
        const body = new URLSearchParams();
        body.append("user_answer", answerInput.value);
        body.append("action", "save");

        const response = await fetch(workspaceForm.action || window.location.href, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken,
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/x-www-form-urlencoded",
          },
          body: body.toString(),
        });

        if (response.ok) {
          const data = await response.json();
          if (saveStatusBadge) {
            saveStatusBadge.textContent = `Saved at ${data.saved_at}`;
            saveStatusBadge.className = "pw-badge pw-badge-success";
          }
          const answeredStatEl = document.getElementById("workspaceAnsweredCount");
          if (answeredStatEl && typeof data.answered_count !== "undefined") {
            answeredStatEl.textContent = data.answered_count;
          }
        }
      } catch (err) {
        console.error("Error saving answer:", err);
      } finally {
        saveAjaxBtn.disabled = false;
        saveAjaxBtn.innerHTML = originalHtml;
      }
    });
  }

  // Prevent accidental double-submission on final interview submit
  const finalSubmitForm = document.getElementById("finalSubmitForm");
  const finalSubmitBtn = document.getElementById("finalSubmitBtn");
  if (finalSubmitForm && finalSubmitBtn) {
    finalSubmitForm.addEventListener("submit", function () {
      finalSubmitBtn.disabled = true;
      finalSubmitBtn.innerHTML =
        '<span class="spinner-border spinner-border-sm me-2"></span>Evaluating Answers...';
    });
  }
});
