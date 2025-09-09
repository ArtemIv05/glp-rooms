const $ = (s) => document.querySelector(s);

function backend() {
  const url = $("#backendUrl").value.trim();
  return url.endsWith("/") ? url.slice(0, -1) : url;
}

async function api(path, opts = {}) {
  const res = await fetch(backend() + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.json();
}

function toast(msg, kind = "ok") {
  const t = $("#toast");
  t.textContent = msg;
  t.className = kind === "ok" ? "ok" : "err";
  setTimeout(() => (t.textContent = ""), 4000);
}

function isoFromLocal(dtLocal) {
  if (!dtLocal) return "";
  return dtLocal.length === 16 ? dtLocal + ":00" : dtLocal;
}

$("#btnPing").addEventListener("click", async () => {
  try {
    const h = await api("/health");
    $("#pingResult").textContent = `${h.status} • ${h.db_url}`;
    toast("Połączono z backendem");
  } catch (e) {
    $("#pingResult").textContent = "błąd";
    toast("Błąd połączenia: " + e.message, "err");
  }
});

async function loadRooms() {
  const wrap = $("#roomsList");
  wrap.innerHTML = "Ładowanie...";
  try {
    const rooms = await api("/rooms");
    if (!rooms.length) {
      wrap.textContent = "Brak sal.";
      return;
    }
    wrap.innerHTML = "";
    rooms.forEach((r) => {
      const el = document.createElement("div");
      el.className = "item";
      el.innerHTML = `
        <div><span class="badge">#${r.id}</span><b>${r.name}</b></div>
        <div>Pojemność: ${r.capacity} • Lokalizacja: ${r.location ?? "-"}</div>
        <div>Projektor: ${r.has_projector ? "tak" : "nie"} • Wyposażenie: ${r.equipment ?? "-"}</div>
      `;
      wrap.appendChild(el);
    });
  } catch (e) {
    wrap.textContent = "Błąd: " + e.message;
  }
}

$("#btnReloadRooms").addEventListener("click", loadRooms);

$("#btnCreateRoom").addEventListener("click", async () => {
  const name = $("#roomName").value.trim();
  const capacity = parseInt($("#roomCapacity").value, 10);
  const location = $("#roomLocation").value.trim();
  const has_projector = $("#roomProj").checked;
  const equipment = $("#roomEquip").value.trim();

  if (!name || !capacity) {
    toast("Podaj nazwę i pojemność", "err");
    return;
  }
  try {
    await api("/rooms", {
      method: "POST",
      body: JSON.stringify({
        name,
        capacity,
        location: location || null,
        has_projector,
        equipment: equipment || null,
      }),
    });
    toast("Sala utworzona");
    $("#roomName").value = "";
    $("#roomCapacity").value = "";
    $("#roomLocation").value = "";
    $("#roomProj").checked = false;
    $("#roomEquip").value = "";
    loadRooms();
  } catch (e) {
    toast("Błąd: " + e.message, "err");
  }
});

async function listReservations() {
  const wrap = $("#resList");
  wrap.innerHTML = "Ładowanie...";

  const room = $("#listRoomId").value;
  const day = $("#listDay").value;
  const tz = $("#listTz").value || "Europe/Warsaw";

  const qs = new URLSearchParams();
  if (room) qs.set("room_id", room);
  if (day) qs.set("day", day);
  if (tz) qs.set("timezone", tz);

  try {
    const items = await api("/reservations?" + qs.toString());
    if (!items.length) {
      wrap.textContent = "Brak rezerwacji.";
      return;
    }
    wrap.innerHTML = "";
    items.forEach((r) => {
      const el = document.createElement("div");
      el.className = "item";
      el.innerHTML = `
        <div><span class="badge">#${r.id}</span><b>${r.title}</b> • sala #${r.room_id}</div>
        <div>UTC: ${r.start_utc} → ${r.end_utc}</div>
      `;
      wrap.appendChild(el);
    });
  } catch (e) {
    wrap.textContent = "Błąd: " + e.message;
  }
}

$("#btnListRes").addEventListener("click", listReservations);

$("#btnCreateRes").addEventListener("click", async () => {
  const room_id = parseInt($("#resRoomId").value, 10);
  const title = $("#resTitle").value.trim();
  const start = isoFromLocal($("#resStart").value);
  const end = isoFromLocal($("#resEnd").value);
  const timezone = $("#resTz").value || "Europe/Warsaw";

  if (!room_id || !title || !start || !end) {
    toast("Uzupełnij room_id, tytuł, start i koniec", "err");
    return;
  }
  try {
    const out = await api("/reservations", {
      method: "POST",
      body: JSON.stringify({ room_id, title, start, end, timezone }),
    });
    toast(`Zarezerwowano (#${out.id})`);
    listReservations();
  } catch (e) {
    toast("Błąd: " + e.message, "err");
  }
});

$("#btnDelRes").addEventListener("click", async () => {
  const id = parseInt($("#delResId").value, 10);
  if (!id) {
    toast("Podaj ID rezerwacji", "err");
    return;
  }
  try {
    await api(`/reservations/${id}`, { method: "DELETE" });
    toast("Rezerwacja usunięta");
    listReservations();
  } catch (e) {
    toast("Błąd: " + e.message, "err");
  }
});

$("#btnCheckAvail").addEventListener("click", async () => {
  const start = isoFromLocal($("#avStart").value);
  const end = isoFromLocal($("#avEnd").value);
  const timezone = $("#avTz").value || "Europe/Warsaw";
  const min_capacity = $("#avCap").value;
  const has_projector = $("#avProj").checked ? "true" : "";
  const equipment = $("#avEquip").value.trim();

  if (!start || !end) {
    toast("Ustaw start i koniec", "err");
    return;
  }

  const qs = new URLSearchParams({ start, end, timezone });
  if (min_capacity) qs.set("min_capacity", String(parseInt(min_capacity, 10)));
  if (has_projector) qs.set("has_projector", "true");
  if (equipment) qs.set("equipment", equipment);

  const wrap = $("#availList");
  wrap.textContent = "Sprawdzanie...";
  try {
    const rooms = await api("/availability?" + qs.toString());
    if (!rooms.length) {
      wrap.textContent = "Brak wolnych sal.";
      return;
    }
    wrap.innerHTML = "";
    rooms.forEach((r) => {
      const el = document.createElement("div");
      el.className = "item";
      el.innerHTML = `
        <div><span class="badge">#${r.room_id}</span><b>${r.room_name}</b></div>
        <div>Pojemność: ${r.capacity} • Lokalizacja: ${r.location ?? "-"}</div>
        <div>Projektor: ${r.has_projector ? "tak" : "nie"} • Wyposażenie: ${r.equipment ?? "-"}</div>
      `;
      wrap.appendChild(el);
    });
  } catch (e) {
    wrap.textContent = "Błąd: " + e.message;
  }
});

window.addEventListener("DOMContentLoaded", () => {
  loadRooms();
  const today = new Date();
  $("#listDay").value = today.toISOString().slice(0, 10);
});
