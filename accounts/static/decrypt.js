console.log("decrypt.js loaded");

/* ---------------- GLOBAL STATE ---------------- */

let currentFileId = null;
let currentFileName = null;

/* ---------------- OPEN DECRYPT MODAL ---------------- */

function downloadAndDecrypt(btn) {
  currentFileId = btn.dataset.fileId;
  currentFileName = btn.dataset.fileName;

  document.getElementById("decryptKeyInput").value = "";
  document.getElementById("decryptError").classList.add("hidden");

  const modal = document.getElementById("decryptModal");
  modal.classList.remove("hidden");
  modal.classList.add("flex");
}

/* ---------------- CLOSE MODAL ---------------- */

function closeDecryptModal() {
  const modal = document.getElementById("decryptModal");
  modal.classList.add("hidden");
  modal.classList.remove("flex");
}

/* ---------------- CONFIRM DECRYPT ---------------- */

async function confirmDecrypt() {
  const keyB64 = document
    .getElementById("decryptKeyInput")
    .value
    .replace(/\s+/g, "");

  const error = document.getElementById("decryptError");

  if (!keyB64) {
    error.innerText = "❌ Encryption key is required";
    error.classList.remove("hidden");
    return;
  }

  /* 🔐 RATE LIMIT CHECK */
  const statusRes = await fetch(`/api/decrypt-status/${currentFileId}/`);

  const statusData = await statusRes.json();

  if (statusData.blocked) {
    error.innerText =
      "⛔ Too many wrong attempts. Try again after " + statusData.until;
    error.classList.remove("hidden");
    return;
  }

  try {
    /* ⬇ DOWNLOAD ENCRYPTED FILE */
    const response = await fetch(`/download/${currentFileId}/`);
    if (!response.ok) throw new Error("Download failed");

    const encryptedBuffer = await response.arrayBuffer();
    const encryptedData = new Uint8Array(encryptedBuffer);

    /* 🔐 SPLIT IV + CIPHERTEXT */
    const iv = encryptedData.slice(0, 12);
    const cipherText = encryptedData.slice(12);

    /* 🔑 IMPORT KEY */
    const keyBytes = Uint8Array.from(atob(keyB64), c => c.charCodeAt(0));

    const cryptoKey = await crypto.subtle.importKey(
      "raw",
      keyBytes,
      "AES-GCM",
      false,
      ["decrypt"]
    );

    /* 🔓 DECRYPT */
    const decrypted = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv },
      cryptoKey,
      cipherText
    );
/* 📊 INFORM BACKEND: SUCCESSFUL DECRYPT */
await fetch(`/api/mark-downloaded/${currentFileId}/`);

    /* 📥 FORCE DOWNLOAD */
    const blob = new Blob([decrypted], {
      type: "application/octet-stream"
    });

    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");

    const cleanName = currentFileName
      .split("/")
      .pop()
      .replace(".enc", "");

    a.href = url;
    a.download = cleanName;

    closeDecryptModal();
    showSuccessToast();

    setTimeout(() => {
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }, 500);

    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 2000);

  } catch (e) {
    error.innerText = "❌ Invalid encryption key";
    error.classList.remove("hidden");

    /* 🔐 LOG SECURITY EVENT */
    fetch("/api/security-log/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
  event: "Failed decryption attempt (invalid key)",
  file_id: currentFileId
})

    });
  }
}

/* ---------------- SUCCESS TOAST ---------------- */

function showSuccessToast() {
  const toast = document.getElementById("successToast");
  if (!toast) return;

  toast.classList.remove("hidden");

  setTimeout(() => {
    toast.classList.add("hidden");
  }, 3000);
}

/* ---------------- DELETE MODAL ---------------- */

function openDeleteModal(btn) {
  const url = btn.dataset.deleteUrl;
  document.getElementById("confirmDeleteBtn").href = url;

  const modal = document.getElementById("deleteModal");
  modal.classList.remove("hidden");
  modal.classList.add("flex");
}

function closeDeleteModal() {
  const modal = document.getElementById("deleteModal");
  modal.classList.add("hidden");
  modal.classList.remove("flex");
}

/* ---------------- FILE FILTER ---------------- */

function filterFiles() {
  const query = document.getElementById("searchInput").value.toLowerCase();
  const filter = document.getElementById("dateFilter").value;

  const items = document.querySelectorAll(".file-item");
  const today = new Date();

  items.forEach(item => {
    const name = item.dataset.name;
    const date = new Date(item.dataset.date);

    let show = name.includes(query);

    if (filter === "today") {
      show = show && date.toDateString() === today.toDateString();
    }

    if (filter === "7days") {
      const diff = (today - date) / (1000 * 60 * 60 * 24);
      show = show && diff <= 7;
    }

    item.style.display = show ? "flex" : "none";
  });
}
