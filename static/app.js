const tg = window.Telegram?.WebApp;
if (tg) { tg.ready(); tg.expand(); }
document.querySelectorAll(".tab").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(x => x.classList.remove("active"));
    document.querySelectorAll(".panel").forEach(x => x.classList.remove("active"));
    button.classList.add("active");
    document.getElementById(button.dataset.tab).classList.add("active");
    if (tg?.HapticFeedback) tg.HapticFeedback.selectionChanged();
  });
});
