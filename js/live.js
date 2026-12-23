(() => {
  const one = (s) => document.querySelector(s),
    many = (s) => [...document.querySelectorAll(s)];
  const quiet = matchMedia("(prefers-reduced-motion: reduce)");
  function enter(el, play) {
    if (quiet.matches || !window.IntersectionObserver) return;
    const watcher = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          watcher.disconnect();
          play();
        }
      },
      { threshold: 0.08 },
    );
    watcher.observe(el);
  }
  function button(title, caption) {
    const node = document.createElement("button");
    node.type = "button";
    node.setAttribute("aria-label", title);
    node.textContent = caption;
    return node;
  }
  for (const el of many(
    ".hero,.morning,.promise,.outro,.refund-card,#map,.weekend img,.weekend,.vehicle,.feature h2,#how li,.cancel,.invite,.btn",
  )) {
    enter(el, () => el.classList.add("arrive"));
  }
  for (const a of many("a.btn")) {
    if (a.textContent.trim().endsWith("→")) {
      a.textContent = a.textContent.trim().slice(0, -1);
      a.classList.add("arrow");
    }
  }
  if (one("#sample")) {
    for (const el of many(".stats strong")) {
      const target = parseInt(el.textContent.replace(/\D/g, "")),
        template = el.textContent;
      if (!Number.isFinite(target)) continue;
      enter(el, () => {
        const start = performance.now();
        function frame(now) {
          const t = Math.min(1, Math.max(0, (now - start) / 850));
          el.textContent = template.replace(
            /\d+/,
            Math.round(target * (1 - (1 - t) ** 3)),
          );
          if (t < 1) requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
      });
    }
    const demo = one(".demo");
    let timer;
    function replay() {
      clearTimeout(timer);
      demo.classList.remove("running");
      void demo.offsetWidth;
      demo.classList.add("running");
      timer = setTimeout(() => demo.classList.remove("running"), 4600);
    }
    enter(one(".sequence"), replay);
    one("#replay").onclick = replay;
    const belt = one(".belt"),
      duplicate = belt.firstElementChild.cloneNode(true);
    duplicate.setAttribute("aria-hidden", "true");
    belt.append(duplicate);
    one("#pause").onclick = (e) => {
      const paused = belt.classList.toggle("paused");
      e.currentTarget.textContent = paused ? "▶︎" : "Ⅱ";
      e.currentTarget.setAttribute("aria-label", paused ? "Resume scrolling" : "Pause scrolling");
    };
    many(".photo").forEach((photo, i) => {
      const box = document.createElement("div");
      box.className = "gallery";
      photo.before(box);
      box.append(photo);
      const title = box.nextElementSibling.querySelector("h3").textContent;
      const label = document.createElement("div");
      label.setAttribute("aria-live", "polite");
      const previous = button("Previous image of " + title, "‹"),
        next = button("Next image of " + title, "›");
      box.append(previous, next, label);
      const views = ["Exterior", "Cabin", "Dashboard", "Cargo area"];
      let slide = 0,
        x,
        y;
      function move(delta) {
        updatePlayback();
        slide = (slide + delta + 4) % 4;
        photo.style.backgroundImage = slide
          ? 'url("media/live/cabin-' + (3 * i + slide - 1) + '.webp")'
          : "";
        photo.classList.toggle("inside", !!slide);
        photo.setAttribute(
          "aria-label",
          title + " · " + views[slide] + " illustration",
        );
        label.textContent = views[slide] + "  ·  " + (slide + 1) + " / 4";
      }
      previous.onclick = () => move(-1);
      next.onclick = () => move(1);
      box.onkeydown = (e) => {
        if (["ArrowRight", "ArrowLeft"].includes(e.key))
          move(e.key === "ArrowRight" ? 1 : -1);
      };
      photo.ontouchstart = (e) => {
        x = e.touches[0].clientX;
        y = e.touches[0].clientY;
      };
      photo.ontouchend = (e) => {
        const end = e.changedTouches[0],
          dx = end.clientX - x;
        if (Math.abs(dx) > Math.max(40, Math.abs(end.clientY - y)))
          move(dx < 0 ? 1 : -1);
      };
      const toggle = button("Pause slideshow", "Ⅱ");
      toggle.className = "slideshow-control";
      box.append(toggle);
      let timer, visible = false, paused = quiet.matches;
      function updatePlayback() {
        clearTimeout(timer);
        toggle.textContent = paused ? "▶︎" : "Ⅱ";
        toggle.setAttribute("aria-label", paused ? "Play slideshow" : "Pause slideshow");
        label.setAttribute("aria-live", paused ? "polite" : "off");
        if (visible && !paused && !document.hidden) {
          timer = setTimeout(() => move(1), 2000);
        }
      }
      toggle.onclick = () => {
        paused = !paused;
        updatePlayback();
      };
      new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        updatePlayback();
      }).observe(box);
      document.addEventListener("visibilitychange", updatePlayback);
      move(0);
    });
    const city = one("#city"),
      map = one("#map"),
      link = one("#near");
    const cities = [
      ["Seattle, WA", 15.3, 7.5],
      ["Los Angeles, CA", 14.2, 58.8],
      ["Dallas, TX", 52.7, 71],
      ["Chicago, IL", 67.8, 36.5],
      ["Miami, FL", 85.7, 92.4],
      ["New York, NY", 90.3, 34.8],
    ];
    for (const [name, x, y] of cities) {
      const pin = button(name, "");
      pin.title = name;
      pin.style.left = x + "%";
      pin.style.top = y + "%";
      pin.onclick = () => {
        city.value = name;
        city.onchange();
      };
      map.append(pin);
      city.add(new Option(name, name));
    }
    city.onchange = () => {
      const url = new URL(link.href);
      url.searchParams.set("city", city.value);
      link.href = url.href;
      link.textContent = "Search in " + city.value.split(",")[0] + " ";
      for (const pin of map.children)
        pin.setAttribute("aria-pressed", String(pin.title === city.value));
    };
    city.value = "Dallas, TX";
    city.onchange();
  }
  if (one("#car-form")) {
    const form = one("#car-form"),
      make = form.elements.Make,
      model = form.elements.Model,
      color = form.querySelector('[name^="Colors"]');
    const icons = [
      "M3 16V9l3-5h12l3 5v7H3ZM3 9h18M6 13h2m8 0h2M5 16v3m14-3v3",
      "M12 2v20M17 6H9a3 3 0 0 0 0 6h6a3 3 0 0 1 0 6H6",
      "M3 7h4m5 0h9M3 17h10m5 0h3M7 4h5v6H7zM13 14h5v6h-5z",
      "M3 5h18v14H3zM3 5l9 8 9-8",
    ];
    one("#milestones").innerHTML = ["Vehicle", "Budget", "Features", "Contact"]
      .map(
        (v, i) =>
          '<div><svg viewBox="0 0 24 24"><path d="' +
          icons[i] +
          '"/></svg>' +
          v +
          "</div>",
      )
      .join("");
    const preview = one("#preview"),
      colors = ["White", "Blue", "Silver"],
      cars = [
        "Toyota Grand Highlander",
        "Toyota Highlander",
        "Honda Pilot",
        "Mazda CX-9",
      ];
    function render() {
      const index = cars.findIndex(
        (v) =>
          v.toLowerCase() ===
          (make.value.trim() + " " + model.value.trim()).toLowerCase(),
      );
      preview.hidden = index < 0;
      if (index < 0) return;
      const selected = colors.findIndex(
        (c) => c.toLowerCase() === color.value.trim().toLowerCase(),
      );
      const shade = Math.max(selected, 0);
      one("#preview img").src =
        "media/live/paint-" + (index * 3 + shade) + ".webp";
      one("#preview img").alt =
        colors[shade] + " " + cars[index] + " illustration";
      one("#preview strong").textContent = cars[index];
      for (const btn of one(".paints").children)
        btn.setAttribute(
          "aria-pressed",
          String(btn.textContent === colors[selected]),
        );
    }
    colors.forEach((name) => {
      const btn = button(name, name);
      btn.onclick = () => {
        color.value = color.value === name ? "" : name;
        render();
      };
      one(".paints").append(btn);
    });
    form.addEventListener("input", render);
    form.addEventListener("change", render);
    window.addEventListener("pageshow", render);
  }
})();
