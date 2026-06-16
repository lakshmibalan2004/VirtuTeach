// js/tutorSelect.js
function selectTutor(name) {
  localStorage.setItem("selectedTutor", name);

  // Visual feedback: briefly highlight selected card
  const cards = document.querySelectorAll(".vt-tutor-card");
  cards.forEach(c => c.style.transform = "");

  // Navigate to topic selection
  window.location.href = "topics.html";
}
