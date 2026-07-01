console.log("encrypt.js loaded successfully");

/* ---------------- CLEAR FILE ERROR ---------------- */

function clearFileError() {
  const fileError = document.getElementById("fileError");
  if (fileError) {
    fileError.classList.add("hidden");
  }
}

/* ---------------- MAIN ENCRYPT + UPLOAD ---------------- */

async function encryptAndUpload() {
  console.log("Encrypt button clicked");

  const status = document.getElementById("status");
  const fileError = document.getElementById("fileError");
  const fileInput = document.getElementById("fileInput");

  // Reset UI
  if (status) status.innerText = "";
  if (fileError) fileError.classList.add("hidden");

  // ❌ No file selected
  if (!fileInput || fileInput.files.length === 0) {
    if (fileError) fileError.classList.remove("hidden");
    return;
  }

  const file = fileInput.files[0];

  try {
    /* 1️⃣ Generate AES key */
    const key = await crypto.subtle.generateKey(
      { name: "AES-GCM", length: 256 },
      true,
      ["encrypt", "decrypt"]
    );

    /* 2️⃣ Export key → Base64 */
    const rawKey = await crypto.subtle.exportKey("raw", key);
    const base64Key = btoa(
      String.fromCharCode(...new Uint8Array(rawKey))
    );

    /* 3️⃣ Encrypt file */
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const fileBuffer = await file.arrayBuffer();

    const encryptedBuffer = await crypto.subtle.encrypt(
      { name: "AES-GCM", iv },
      key,
      fileBuffer
    );

    /* 4️⃣ Combine IV + encrypted data */
    const encryptedData = new Uint8Array(iv.length + encryptedBuffer.byteLength);
    encryptedData.set(iv, 0);
    encryptedData.set(new Uint8Array(encryptedBuffer), iv.length);

    const encryptedFile = new File(
      [encryptedData],
      file.name + ".enc",
      { type: "application/octet-stream" }
    );

    /* 5️⃣ Upload to server */
    const formData = new FormData();
    formData.append("file", encryptedFile);

    const res = await fetch("/api/upload/", {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      throw new Error("Upload failed");
    }

    /* 6️⃣ Success status */
    if (status) {
      status.innerText = "✅ File encrypted and uploaded successfully";
      status.className = "mt-4 text-center font-semibold text-green-600";
    }

    /* 7️⃣ Show key modal */
    showKeyModal(base64Key);

  } catch (err) {
    console.error(err);
    if (status) {
      status.innerText = "❌ Encryption or upload failed";
      status.className = "mt-4 text-center font-semibold text-red-600";
    }
  }
}

/* ---------------- KEY MODAL FUNCTIONS ---------------- */

function showKeyModal(key) {
  const keyText = document.getElementById("keyText");
  const modal = document.getElementById("keyModal");

  if (keyText) keyText.value = key;
  if (modal) {
    modal.classList.remove("hidden");
    modal.classList.add("flex");
  }
}

function closeKeyModal() {
  const modal = document.getElementById("keyModal");
  const status = document.getElementById("status");
  const fileInput = document.getElementById("fileInput");

  if (modal) {
    modal.classList.add("hidden");
    modal.classList.remove("flex");
  }

  if (status) status.innerText = "";
  if (fileInput) fileInput.value = "";
}

function copyKey(btn) {
  const key = document.getElementById("keyText").value;

  navigator.clipboard.writeText(key).then(() => {
    const originalText = btn.innerText;

    btn.innerText = "✔ Copied";
    btn.classList.remove("bg-blue-600", "hover:bg-blue-700");
    btn.classList.add("bg-green-600");

    setTimeout(() => {
      btn.innerText = originalText;
      btn.classList.remove("bg-green-600");
      btn.classList.add("bg-blue-600", "hover:bg-blue-700");
    }, 1500);
  });
}

function downloadKey() {
  const key = document.getElementById("keyText").value;

  const blob = new Blob(
    ["ShieldDrive Encryption Key\n\n" + key],
    { type: "text/plain" }
  );

  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "shielddrive-key.txt";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}
