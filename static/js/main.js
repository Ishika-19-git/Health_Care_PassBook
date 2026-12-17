// Health Care PassBook - Client-Side Enhancements & Validation
document.addEventListener("DOMContentLoaded", () => {
  // 1. Auto-dismiss flash alerts after 5 seconds
  const alerts = document.querySelectorAll("[data-auto-dismiss]");
  alerts.forEach((alert) => {
    setTimeout(() => {
      alert.style.opacity = "0";
      alert.style.transform = "translateY(-6px)";
      setTimeout(() => alert.remove(), 300);
    }, 5000);
  });

  // 2. Role switcher on Registration page
  const roleRadios = document.querySelectorAll('input[name="role"]');
  const patientFields = document.getElementById("patient-extra-fields");
  const doctorFields = document.getElementById("doctor-extra-fields");

  function updateRoleFields() {
    const checked = document.querySelector('input[name="role"]:checked');
    if (!checked || !patientFields || !doctorFields) return;
    if (checked.value === "doctor") {
      patientFields.classList.add("hidden");
      doctorFields.classList.remove("hidden");
    } else {
      doctorFields.classList.add("hidden");
      patientFields.classList.remove("hidden");
    }
  }

  if (roleRadios.length > 0) {
    roleRadios.forEach((radio) => radio.addEventListener("change", updateRoleFields));
    updateRoleFields();
  }

  // 3. File upload drag-and-drop & preview label
  const fileInput = document.getElementById("document-upload");
  const fileLabel = document.getElementById("file-selected-name");
  if (fileInput && fileLabel) {
    fileInput.addEventListener("change", () => {
      if (fileInput.files && fileInput.files.length > 0) {
        const file = fileInput.files[0];
        const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
        if (file.size > 5 * 1024 * 1024) {
          fileLabel.textContent = `File too large (${sizeMB} MB). Max allowed is 5 MB.`;
          fileLabel.classList.remove("text-purple-700");
          fileLabel.classList.add("text-rose-600");
          fileInput.value = "";
        } else {
          fileLabel.textContent = `Selected: ${file.name} (${sizeMB} MB)`;
          fileLabel.classList.remove("text-rose-600");
          fileLabel.classList.add("text-purple-700");
        }
      }
    });
  }

  // 4. Delete Confirmation Modal
  const deleteModal = document.getElementById("delete-confirm-modal");
  const deleteForm = document.getElementById("delete-confirm-form");
  const deleteRecordTitle = document.getElementById("delete-record-title");

  document.querySelectorAll("[data-delete-url]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!deleteModal || !deleteForm) return;
      deleteForm.action = btn.getAttribute("data-delete-url");
      if (deleteRecordTitle) {
        deleteRecordTitle.textContent = btn.getAttribute("data-record-title") || "this record";
      }
      deleteModal.classList.remove("hidden");
      deleteModal.classList.add("flex");
    });
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!deleteModal) return;
      deleteModal.classList.add("hidden");
      deleteModal.classList.remove("flex");
    });
  });
});
