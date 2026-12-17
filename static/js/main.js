(function () {
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("backdrop");
  const btn = document.getElementById("menuBtn");
  if (!sidebar || !btn) return;
  const toggle = (open) => {
    sidebar.classList.toggle("open", open);
    backdrop.classList.toggle("show", open);
  };
  btn.addEventListener("click", () => toggle(!sidebar.classList.contains("open")));
  backdrop.addEventListener("click", () => toggle(false));
})();