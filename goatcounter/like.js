// The like button at the end of an article. A like is a GoatCounter event, and the
// number comes from GoatCounter's public counter. That number can be four hours
// old, so this browser also remembers the number it showed after the click.
(function () {
  var box = document.querySelector(".like"), gc = window.goatcounter;
  if (!box || !gc || !gc.count || !window.fetch) return;
  var button = box.querySelector("button"), label = box.querySelector(".like-label"),
      number = box.querySelector(".like-number"), status = box.querySelector("[role=status]");
  var path = box.dataset.path, key = "liked:" + path;
  var liked = false, least = 0, counted = null, justNow = false;

  try {
    var saved = localStorage.getItem(key);
    liked = saved !== null;
    least = Number(saved) || 0;
  } catch (e) {}

  function save() {
    try { localStorage.setItem(key, String(least)); } catch (e) {}
  }

  function show() {
    var total = Math.max(counted || 0, least);
    label.textContent = liked ? "Liked" : "Like";
    number.textContent = total ? total.toLocaleString("en") : "";
    button.classList.toggle("on", liked);
  }

  button.addEventListener("click", function () {
    if (liked) return;
    liked = justNow = true;
    if (counted !== null) least = counted + 1;
    save();
    show();
    status.textContent = "Liked";
    // no_session: without it, a second reader on the same network and browser
    // version would not be counted. This browser sends one like per article.
    try { gc.count({ path: path, title: box.dataset.title, event: true, no_session: true }); } catch (e) {}
  });

  show();
  box.hidden = false;

  fetch(box.dataset.counter).then(function (reply) {
    if (reply.status === 404) return { count: "0" };  // nobody has liked it yet
    if (!reply.ok) throw reply.status;
    return reply.json();
  }).then(function (data) {
    counted = Number(String(data.count).replace(/\D/g, ""));  // "1 234" or "1,234"
    if (justNow && !least) {  // clicked before the number arrived
      least = counted + 1;
      save();
    }
    show();
  }).catch(function () {});  // no number, but the button still works
})();
