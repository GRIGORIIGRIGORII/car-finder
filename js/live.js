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
    // Albers USA percentages for usa.svg (scale 1300, translate [487.5,305]).
    const cities = [
      ["Montgomery, AL", 72.09, 71.00, "Alabama"],
      ["Juneau, AK", 23.00, 89.69, "Alaska"],
      ["Phoenix, AZ", 24.98, 64.47, "Arizona"],
      ["Little Rock, AR", 60.83, 63.57, "Arkansas"],
      ["Sacramento, CA", 11.23, 40.02, "California"],
      ["Denver, CO", 39.13, 44.17, "Colorado"],
      ["Hartford, CT", 91.83, 30.19, "Connecticut"],
      ["Dover, DE", 88.56, 41.32, "Delaware"],
      ["Tallahassee, FL", 76.34, 77.38, "Florida"],
      ["Atlanta, GA", 75.24, 65.34, "Georgia"],
      ["Honolulu, HI", 31.74, 88.57, "Hawaii"],
      ["Boise, ID", 22.35, 25.41, "Idaho"],
      ["Springfield, IL", 64.82, 44.54, "Illinois"],
      ["Indianapolis, IN", 70.65, 43.83, "Indiana"],
      ["Des Moines, IA", 58.07, 38.45, "Iowa"],
      ["Topeka, KS", 54.72, 47.90, "Kansas"],
      ["Frankfort, KY", 73.21, 49.19, "Kentucky"],
      ["Baton Rouge, LA", 63.38, 79.22, "Louisiana"],
      ["Augusta, ME", 94.86, 19.14, "Maine"],
      ["Annapolis, MD", 87.03, 42.54, "Maryland"],
      ["Boston, MA", 94.04, 26.95, "Massachusetts"],
      ["Lansing, MI", 72.55, 32.49, "Michigan"],
      ["Saint Paul, MN", 58.71, 26.06, "Minnesota"],
      ["Jackson, MS", 64.95, 72.27, "Mississippi"],
      ["Jefferson City, MO", 60.71, 49.42, "Missouri"],
      ["Helena, MT", 29.93, 16.77, "Montana"],
      ["Lincoln, NE", 53.05, 41.40, "Nebraska"],
      ["Carson City, NV", 14.38, 39.19, "Nevada"],
      ["Concord, NH", 92.81, 24.26, "New Hampshire"],
      ["Trenton, NJ", 89.29, 37.04, "New Jersey"],
      ["Santa Fe, NM", 36.59, 58.79, "New Mexico"],
      ["Albany, NY", 89.66, 27.69, "New York"],
      ["Raleigh, NC", 84.75, 55.34, "North Carolina"],
      ["Bismarck, ND", 46.94, 19.07, "North Dakota"],
      ["Columbus, OH", 75.86, 42.08, "Ohio"],
      ["Oklahoma City, OK", 51.47, 61.10, "Oklahoma"],
      ["Salem, OR", 12.66, 16.33, "Oregon"],
      ["Harrisburg, PA", 85.81, 38.09, "Pennsylvania"],
      ["Providence, RI", 93.80, 29.12, "Rhode Island"],
      ["Columbia, SC", 81.20, 63.01, "South Carolina"],
      ["Pierre, SD", 47.35, 28.04, "South Dakota"],
      ["Nashville, TN", 70.40, 57.28, "Tennessee"],
      ["Austin, TX", 50.87, 80.22, "Texas"],
      ["Salt Lake City, UT", 28.01, 37.95, "Utah"],
      ["Montpelier, VT", 90.64, 21.20, "Vermont"],
      ["Richmond, VA", 86.08, 48.29, "Virginia"],
      ["Olympia, WA", 14.14, 9.06, "Washington"],
      ["Charleston, WV", 78.67, 47.41, "West Virginia"],
      ["Madison, WI", 64.76, 32.46, "Wisconsin"],
      ["Cheyenne, WY", 39.68, 39.07, "Wyoming"],
      ["Seattle, WA", 15.3, 7.5],
      ["Los Angeles, CA", 14.2, 58.8],
      ["Dallas, TX", 52.7, 71],
      ["Chicago, IL", 67.8, 36.5],
      ["Miami, FL", 85.7, 92.4],
      ["New York, NY", 90.3, 34.8],
    ];
    const groups = ["State capitals", "Other cities"].map((label) => {
      const group = document.createElement("optgroup");
      group.label = label;
      city.append(group);
      return group;
    });
    for (const [name, x, y, state] of cities) {
      const pin = button(name, "");
      pin.title = name;
      if (!state) pin.className = "other-city";
      pin.style.left = x + "%";
      pin.style.top = y + "%";
      pin.onclick = () => {
        city.value = name;
        city.onchange();
      };
      map.append(pin);
      const label = state ? state + " — " + name.split(",")[0] : name;
      groups[state ? 0 : 1].append(new Option(label, name));
    }
    // Let a tap just outside a small marker pick the nearest visible capital.
    map.addEventListener("click", (event) => {
      if (event.target !== map) return;
      let nearest;
      let radius = 18;
      for (const pin of map.children) {
        const box = pin.getBoundingClientRect();
        if (!box.width) continue;
        const distance = Math.hypot(
          event.clientX - box.left - box.width / 2,
          event.clientY - box.top - box.height / 2,
        );
        if (distance < radius) {
          radius = distance;
          nearest = pin;
        }
      }
      nearest?.click();
    });
    city.onchange = () => {
      const url = new URL(link.href);
      url.searchParams.set("city", city.value);
      link.href = url.href;
      link.textContent = "Search in " + city.value.split(",")[0] + " ";
      one("#map-city").value = city.selectedOptions[0].text;
      for (const pin of map.children)
        pin.setAttribute("aria-pressed", String(pin.title === city.value));
    };
    city.value = "Austin, TX";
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
