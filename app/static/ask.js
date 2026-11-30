// Example question buttons fill the question box, so you can edit before asking.
document.querySelectorAll("[data-question]").forEach((button) => {
  button.addEventListener("click", () => {
    const box = document.getElementById("question");
    box.value = button.dataset.question;
    box.focus();
  });
});
