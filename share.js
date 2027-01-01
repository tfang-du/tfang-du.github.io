// The share button at the end of an article. build.py puts this in the page right
// after the button. Without it the X and LinkedIn links stay visible as plain links.
(function () {
  var box = document.querySelector(".share"), button = box.querySelector(".action"),
      menu = box.querySelector(".menu"), status = box.querySelector("[role=status]"),
      copy = menu.querySelector(".copy"), system = menu.querySelector(".system"), timer;
  copy.hidden = !(navigator.clipboard && navigator.clipboard.writeText);
  system.hidden = !navigator.share;
  var items = Array.prototype.filter.call(menu.children, function (item) { return !item.hidden; });

  menu.setAttribute("role", "menu");
  menu.setAttribute("aria-label", "Share this article");
  items.forEach(function (item) { item.setAttribute("role", "menuitem"); item.tabIndex = -1; });
  box.classList.add("ready");
  button.hidden = false;
  menu.hidden = true;

  function open(first) {
    menu.hidden = false;
    button.setAttribute("aria-expanded", "true");
    // Open upwards when there is no room below, and never past the right edge.
    var at = button.getBoundingClientRect(), page = document.documentElement.clientWidth;
    menu.classList.toggle("up", at.bottom + menu.offsetHeight + 16 > innerHeight && at.top > menu.offsetHeight + 16);
    menu.style.left = Math.min(0, page - 12 - at.left - menu.offsetWidth) + "px";
    items[first ? 0 : items.length - 1].focus({ preventScroll: true });
  }

  function close(back) {
    if (menu.hidden) return;
    if (back) button.focus({ preventScroll: true });
    menu.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }

  function say(words) {
    status.textContent = words;
    clearTimeout(timer);
    timer = setTimeout(function () { status.textContent = ""; }, 2500);
  }

  button.addEventListener("click", function () { menu.hidden ? open(true) : close(true); });
  button.addEventListener("keydown", function (event) {
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    open(event.key === "ArrowDown");
  });
  menu.addEventListener("keydown", function (event) {
    var now = items.indexOf(document.activeElement), last = items.length - 1;
    var next = { ArrowDown: now === last ? 0 : now + 1, ArrowUp: now <= 0 ? last : now - 1, Home: 0, End: last }[event.key];
    if (next !== undefined) items[next].focus();
    else if (event.key === " ") document.activeElement.click();
    else if (event.key === "Tab") return close(true);  // Tab then moves on from the button
    else return;
    event.preventDefault();
  });
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") close(true); });
  document.addEventListener("pointerdown", function (event) { if (!box.contains(event.target)) close(false); });
  menu.addEventListener("click", function (event) { if (event.target !== menu) close(true); });

  copy.addEventListener("click", function () {
    navigator.clipboard.writeText(box.dataset.url).then(function () { say("Link copied"); }, function () { say("Not copied"); });
  });
  system.addEventListener("click", function () {
    navigator.share({ title: box.dataset.title, url: box.dataset.url }).catch(function () {});  // closed without sharing
  });
})();
