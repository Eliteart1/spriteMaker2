(() => {
  const socket = io();

  // DOM refs
  const statusEl = document.getElementById("status");
  const listEl = document.getElementById("template-list");
  const canvas = document.getElementById("img-canvas");
  const ctx = canvas.getContext("2d");
  const canvasWrap = document.querySelector(".canvas-wrap");

  const partTypeSelect = document.getElementById("part-type");
  const anchorMode = document.getElementById("anchor-mode");
  const legendWrap = document.getElementById("legend");

  const posX = document.getElementById("pos-x");
  const posY = document.getElementById("pos-y");
  const sliderX = document.getElementById("slider-x");
  const sliderY = document.getElementById("slider-y");
  const showGrid = document.getElementById("show-grid");
  const saveBtn = document.getElementById("save-anchor");
  const delBtn = document.getElementById("delete-anchor");
  const exportBtn = document.getElementById("export-template");
  const savedJson = document.getElementById("saved-json");

  const anchorRadios = () => Array.from(document.querySelectorAll('input[name="anchor"]'));

  // state
  const REQ = {
    BODY: ["HEAD", "HAND"],
    HEAD: ["ATTACH"],
    HAND: ["ATTACH"],
  };
  let partType = "BODY";
  let currentRelPath = null;
  let img = null;
  let imgW = 0, imgH = 0;

  // anchors for current sprite (keys depend on partType)
  let anchors = {};         // e.g. BODY: {HEAD:{x,y}, HAND:{x,y}}  HEAD/HAND: {ATTACH:{x,y}}
  let activeAnchor = null;  // "HEAD"/"HAND"/"ATTACH"

  const setStatus = (msg, level = "info") => {
    statusEl.textContent = msg;
    statusEl.className = `status ${level}`;
    console.log(`[status] ${msg}`);
  };

  // ---------------------------------
  // UI config per part type
  // ---------------------------------
  function configureAnchorUI() {
    const required = REQ[partType];

    // Build legend chips
    legendWrap.innerHTML = "";
    if (partType === "BODY") {
      legendWrap.innerHTML = `
        <span class="chip chip-head">HEAD</span>
        <span class="chip chip-hand">HAND</span>`;
    } else {
      legendWrap.innerHTML = `<span class="chip">ATTACH</span>`;
    }

    // Toggle radio block
    if (partType === "BODY") {
      anchorMode.style.display = "";
      activeAnchor = activeAnchor === "HEAD" || activeAnchor === "HAND" ? activeAnchor : "HEAD";
      // ensure radios reflect active
      anchorRadios().forEach(r => { r.checked = r.value === activeAnchor; });
    } else {
      anchorMode.style.display = "none";
      activeAnchor = "ATTACH";
    }

    // Initialize anchors object with defaults if missing
    const defs = defaultPositionsFor(imgW, imgH);
    anchors = {};
    required.forEach(name => {
      anchors[name] = anchors[name] || { x: defs[name]?.x ?? 0, y: defs[name]?.y ?? 0 };
    });

    // sync controls
    posX.value = anchors[activeAnchor].x | 0;
    posY.value = anchors[activeAnchor].y | 0;
    sliderX.value = anchors[activeAnchor].x | 0;
    sliderY.value = anchors[activeAnchor].y | 0;

    draw();
  }

  // ---------------------------------
  // Canvas sizing & drawing
  // ---------------------------------
  function fitCanvasToContainer() {
    if (!img || !canvasWrap) return;
    const availW = canvasWrap.clientWidth;
    const availH = canvasWrap.clientHeight;
    if (availW <= 0 || availH <= 0) return;

    const scale = Math.min(availW / imgW, availH / imgH);
    canvas.style.width  = Math.floor(imgW * scale) + "px";
    canvas.style.height = Math.floor(imgH * scale) + "px";
  }
  window.addEventListener("resize", () => { fitCanvasToContainer(); draw(); });

  function draw() {
    if (!img) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0);
    if (showGrid.checked) drawGrid();

    // draw anchors depending on part type
    if (partType === "BODY") {
      drawAnchor("HEAD", anchors.HEAD, activeAnchor === "HEAD");
      drawAnchor("HAND", anchors.HAND, activeAnchor === "HAND");
    } else {
      drawAnchor("ATTACH", anchors.ATTACH, true);
    }
  }

  function drawAnchor(name, pt, isActive) {
    if (!pt) return;
    ctx.save();
    ctx.lineWidth = isActive ? 2 : 1;
    let color = "rgba(98,180,255,0.95)"; // default
    if (name === "HEAD") color = "rgba(0,190,255,0.95)";
    if (name === "HAND") color = "rgba(255,200,0,0.95)";
    if (name === "ATTACH") color = "rgba(160,250,160,0.95)";
    ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.moveTo(pt.x + 0.5, 0);
    ctx.lineTo(pt.x + 0.5, imgH);
    ctx.moveTo(0, pt.y + 0.5);
    ctx.lineTo(imgW, pt.y + 0.5);
    ctx.stroke();
    ctx.fillStyle = color;
    ctx.globalAlpha = 0.6;
    ctx.fillRect(pt.x - 2, pt.y - 2, 5, 5);
    ctx.restore();
  }

  function drawGrid() {
    ctx.save();
    ctx.strokeStyle = "rgba(0,0,0,0.15)";
    ctx.lineWidth = 1;
    for (let x = 0.5; x < imgW; x += 1) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, imgH);
      ctx.stroke();
    }
    for (let y = 0.5; y < imgH; y += 1) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(imgW, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  // ---------------------------------
  // Sync helpers
  // ---------------------------------
  function clamp(v, min, max) { return Math.max(min, Math.min(max, v)); }

  function defaultPositionsFor(w, h) {
    // BODY: HEAD near top-center, HAND right-lower quadrant;
    // HEAD/HAND: ATTACH center (user will fine-tune)
    return {
      HEAD:   { x: Math.floor(w / 2), y: Math.max(0, Math.floor(h * 0.18)) },
      HAND:   { x: Math.max(0, Math.floor(w * 0.75)), y: Math.max(0, Math.floor(h * 0.7)) },
      ATTACH: { x: Math.floor(w / 2), y: Math.floor(h / 2) },
    };
  }

  function syncFromInputs() {
    const ax = clamp(parseInt(posX.value || "0", 10), 0, imgW - 1);
    const ay = clamp(parseInt(posY.value || "0", 10), 0, imgH - 1);
    anchors[activeAnchor].x = ax; 
    anchors[activeAnchor].y = ay;
    sliderX.value = ax; 
    sliderY.value = ay;
    draw();
  }
  
  function syncFromSliders() {
    const ax = parseInt(sliderX.value, 10);
    const ay = parseInt(sliderY.value, 10);
    anchors[activeAnchor].x = ax; 
    anchors[activeAnchor].y = ay;
    posX.value = ax; 
    posY.value = ay;
    draw();
  }

  // canvas click (respect CSS scaling)
  canvas.addEventListener("click", (e) => {
    if (!img) return;
    const rect = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) * (canvas.width  / rect.width));
    const y = Math.floor((e.clientY - rect.top)  * (canvas.height / rect.height));
    anchors[activeAnchor].x = clamp(x, 0, imgW - 1);
    anchors[activeAnchor].y = clamp(y, 0, imgH - 1);
    posX.value = anchors[activeAnchor].x;
    posY.value = anchors[activeAnchor].y;
    sliderX.value = anchors[activeAnchor].x;
    sliderY.value = anchors[activeAnchor].y;
    draw();
  });

  posX.addEventListener("input", syncFromInputs);
  posY.addEventListener("input", syncFromInputs);
  sliderX.addEventListener("input", syncFromSliders);
  sliderY.addEventListener("input", syncFromSliders);
  showGrid.addEventListener("change", draw);

  // BODY radio switch
  document.addEventListener("change", (e) => {
    if (e.target && e.target.name === "anchor") {
      activeAnchor = e.target.value;
      posX.value = anchors[activeAnchor].x | 0;
      posY.value = anchors[activeAnchor].y | 0;
      sliderX.value = anchors[activeAnchor].x | 0;
      sliderY.value = anchors[activeAnchor].y | 0;
      draw();
    }
  });

  // ---------------------------------
  // Template list
  // ---------------------------------
  function requestList() {
    socket.emit("get_templates", { part_type: partType });
  }

  function renderList(root, files) {
    listEl.innerHTML = "";
    if (!files || files.length === 0) {
      const li = document.createElement("li");
      li.textContent = "No incomplete files in Raw/";
      li.className = "file-item";
      listEl.appendChild(li);
      return;
    }
    files.forEach((rel) => {
      const li = document.createElement("li");
      li.textContent = rel;
      li.className = "file-item";
      li.addEventListener("click", () => selectTemplate(rel));
      listEl.appendChild(li);
    });
  }

  function selectTemplate(rel) {
    currentRelPath = rel;
    setStatus(`Loading ${rel}...`);
    socket.emit("load_template_image", { rel_path: rel });
    socket.emit("get_saved_anchors", { rel_path: rel, part_type: partType });
  }

  // ---------------------------------
  // Socket wiring
  // ---------------------------------
  socket.on("connect", () => setStatus("Connected", "ok"));

  socket.on("templates_list", (data) => {
    partType = data.part_type || partType;
    renderList(data.root, data.files || []);
  });

  socket.on("template_image", (data) => {
    if (!data.success) {
      setStatus(data.error || "Failed to load image", "err");
      return;
    }
    img = new Image();
    img.onload = () => {
      imgW = img.width; 
      imgH = img.height;
      canvas.width = imgW; 
      canvas.height = imgH;

      sliderX.max = String(Math.max(imgW - 1, 0));
      sliderY.max = String(Math.max(imgH - 1, 0));

      // set defaults for current part type & show proper controls
      configureAnchorUI();

      fitCanvasToContainer();
      draw();
      setStatus(`Loaded ${currentRelPath}`, "ok");
    };
    img.src = data.image;
  });

  socket.on("saved_anchors", (data) => {
    const required = REQ[partType];
    // initialize anchors object if necessary
    const defs = defaultPositionsFor(imgW, imgH);
    anchors = {};
    required.forEach(name => {
      const pt = (data.anchors || {})[name];
      anchors[name] = pt ? { x: pt.x | 0, y: pt.y | 0 } : { x: defs[name].x, y: defs[name].y };
    });

    // Set active anchor for UI
    activeAnchor = partType === "BODY" ? (activeAnchor || "HEAD") : "ATTACH";
    if (partType === "BODY") {
      anchorMode.style.display = "";
      anchorRadios().forEach(r => { r.checked = r.value === activeAnchor; });
    } else {
      anchorMode.style.display = "none";
    }

    // sync controls and draw
    if (img) {
      posX.value = anchors[activeAnchor].x;
      posY.value = anchors[activeAnchor].y;
      sliderX.value = anchors[activeAnchor].x;
      sliderY.value = anchors[activeAnchor].y;
      draw();
    }
    savedJson.textContent = JSON.stringify(anchors, null, 2);
  });

  socket.on("anchor_saved", (data) => {
    if (data.success) {
      setStatus(`Saved ${data.name} @ (${data.x}, ${data.y})`, "ok");
      socket.emit("get_saved_anchors", { rel_path: currentRelPath, part_type: partType });
      requestList(); // may disappear from list once complete
    } else {
      setStatus(data.error || "Save failed", "err");
    }
  });

  socket.on("anchor_deleted", (data) => {
    if (data.success) {
      setStatus(`Deleted ${data.name}`, "ok");
      socket.emit("get_saved_anchors", { rel_path: currentRelPath, part_type: partType });
      requestList();
    } else {
      setStatus(data.error || "Delete failed", "err");
    }
  });

  socket.on("export_result", (data) => {
    if (data.success) {
      // Show the folder path where the sprite and anchors were exported
      setStatus(`✅ Exported to ${data.folder}/ (${data.new_rel} + anchors.json)`, "ok");
      currentRelPath = null; 
      img = null;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      savedJson.textContent = "{}";
      requestList(); // it should vanish from Raw list
    } else {
      setStatus(data.error || "Export failed", "err");
    }
  });

  // ---------------------------------
  // Buttons
  // ---------------------------------
  saveBtn.addEventListener("click", () => {
    if (!currentRelPath || !img) return;
    const pt = anchors[activeAnchor];
    socket.emit("save_anchor", {
      rel_path: currentRelPath,
      part_type: partType,
      anchor_name: activeAnchor,
      x: pt.x,
      y: pt.y
    });
  });

  delBtn.addEventListener("click", () => {
    if (!currentRelPath) return;
    socket.emit("delete_anchor", {
      rel_path: currentRelPath,
      part_type: partType,
      anchor_name: activeAnchor
    });
  });

  exportBtn.addEventListener("click", () => {
    if (!currentRelPath) return;
    socket.emit("export_template", {
      rel_path: currentRelPath,
      part_type: partType
    });
  });

  // Part type switch: refresh list & clear current view
  partTypeSelect.addEventListener("change", () => {
    partType = partTypeSelect.value;
    currentRelPath = null; 
    img = null;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    savedJson.textContent = "{}";

    // reconfigure UI for new partType (no image yet -> uses defaults)
    anchors = {};
    activeAnchor = partType === "BODY" ? "HEAD" : "ATTACH";
    configureAnchorUI();

    requestList();
  });

  // Initial load
  partType = partTypeSelect.value;
  requestList();
})();