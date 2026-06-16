// js/topicSelect.js

// ── Show selected tutor in header pill ──
const tutor = localStorage.getItem("selectedTutor") || "–";
const tutorNameEl = document.getElementById("selectedTutorName");
if (tutorNameEl) tutorNameEl.textContent = tutor;

// ── Apply tutor colour to pill ──
const pill = document.getElementById("tutorPill");
if (pill) {
  if (tutor === "Luna") {
    pill.style.background = "rgba(167,139,250,0.12)";
    pill.style.borderColor = "rgba(167,139,250,0.3)";
    pill.style.color = "#a78bfa";
  } else if (tutor === "Leo") {
    pill.style.background = "rgba(96,165,250,0.12)";
    pill.style.borderColor = "rgba(96,165,250,0.3)";
    pill.style.color = "#60a5fa";
  }
}

// ── Handle topic radio selection ──
const continueBtn = document.getElementById("continueBtn");
const radios = document.querySelectorAll(".vt-topic-radio");
const topicCards = document.querySelectorAll(".vt-topic-card");

radios.forEach(radio => {
  radio.addEventListener("change", () => {
    // Remove selected class from all cards
    topicCards.forEach(c => c.classList.remove("selected"));
    // Add to parent card
    const card = radio.closest(".vt-topic-card");
    if (card) card.classList.add("selected");
    // Enable continue
    if (continueBtn) continueBtn.disabled = false;
  });
});

// ── Allow clicking the entire card to select it ──
topicCards.forEach(card => {
  card.addEventListener("click", (e) => {
    // Don't trigger if clicking the file input, button, or label text directly
    // otherwise it might interfere with the file input popup
    if (e.target.closest('#triggerPdfUpload') || e.target.id === 'pdfUpload') {
      return;
    }
    const radio = card.querySelector(".vt-topic-radio");
    if (radio) {
      radio.checked = true;
      radio.dispatchEvent(new Event("change"));
    }
  });
});

// ── Custom PDF Upload Handling ──
const triggerBtn = document.getElementById("triggerPdfUpload");
const fileInput = document.getElementById("pdfUpload");
const statusDiv = document.getElementById("pdfUploadStatus");
let selectedFile = null;

if (triggerBtn && fileInput) {
  triggerBtn.addEventListener("click", () => {
    fileInput.click();
    // Also select the custom PDF topic radio
    const radio = document.getElementById("topic-pdf");
    if (radio) {
      radio.checked = true;
      radio.dispatchEvent(new Event("change"));
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files.length > 0) {
      selectedFile = e.target.files[0];
      statusDiv.textContent = `Selected: ${selectedFile.name}`;
      localStorage.setItem("selectedTopic", selectedFile.name.replace(".pdf", ""));
      localStorage.setItem("isCustomPdf", "true");
    } else {
      selectedFile = null;
      statusDiv.textContent = "";
    }
  });
}

// ── Continue: save topic, navigate ──
if (continueBtn) {
  continueBtn.addEventListener("click", async () => {
    const checked = document.querySelector(".vt-topic-radio:checked");
    if (!checked) return;

    if (checked.value === "Custom PDF") {
      if (!selectedFile) {
        alert("Please choose a PDF file to upload first.");
        return;
      }

      continueBtn.disabled = true;
      statusDiv.textContent = "Uploading & processing PDF...";
      continueBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';

      const formData = new FormData();
      formData.append("pdf", selectedFile);

      try {
        const response = await fetch("/upload_pdf", {
          method: "POST",
          body: formData
        });

        const result = await response.json();
        if (response.ok) {
          // Store topic name and head over to learning page
          localStorage.setItem("selectedTopic", selectedFile.name.replace(".pdf", ""));
          localStorage.setItem("isCustomPdf", "true");
          window.location.href = "learning.html";
        } else {
          statusDiv.textContent = "Error: " + (result.error || "Upload failed");
          continueBtn.disabled = false;
          continueBtn.innerHTML = '<i class="fas fa-arrow-right"></i> Start Learning';
        }
      } catch (err) {
        statusDiv.textContent = "Error: Network issue";
        continueBtn.disabled = false;
        continueBtn.innerHTML = '<i class="fas fa-arrow-right"></i> Start Learning';
      }
    } else {
      localStorage.setItem("selectedTopic", checked.value);
      localStorage.setItem("isCustomPdf", "false");
      window.location.href = "learning.html";
    }
  });
}