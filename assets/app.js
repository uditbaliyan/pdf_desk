// "/" focuses the tool search
addEventListener("keydown", (e) => {
  const s = document.getElementById("search");
  if (e.key !== "/" || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || !s.offsetParent) return;
  e.preventDefault();
  s.focus();
});
