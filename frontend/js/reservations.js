// GREENFIELD - Rezervasyon işlemleri

(function () {
    const newReservationButton = document.querySelector(".reservation-heading button");
    const reservationTable = document.querySelector(".reservation-table tbody");
    const dateFilter = document.querySelector("#reservation-date");
    const statusFilter = document.querySelector("#reservation-status");

    if (!newReservationButton || !reservationTable || !dateFilter || !statusFilter) {
        return;
    }

    let savedReservations = [];

    try {
        const storedReservations = JSON.parse(
            localStorage.getItem("greenfieldReservations") || "[]"
        );
        savedReservations = Array.isArray(storedReservations) ? storedReservations : [];
    } catch (error) {
        console.error("Kayıtlı rezervasyonlar okunamadı:", error);
        savedReservations = [];
    }

    function normalizeDate(date) {
        if (!date) return "";
        const value = String(date).trim();
        if (value.includes(".")) {
            return value.split(".").reverse().join("-");
        }
        return value;
    }

    function formatDate(date) {
        const value = normalizeDate(date);
        return value ? value.split("-").reverse().join(".") : "";
    }

    function normalizeStatus(status) {
        const value = String(status || "").trim().toLocaleLowerCase("tr-TR");
        if (value === "onaylandı" || value === "confirmed") return "Onaylandı";
        if (value === "iptal" || value === "iptal edildi" || value === "cancelled") {
            return "İptal Edildi";
        }
        if (value === "tamamlandı" || value === "completed") return "Tamamlandı";
        return "Bekliyor";
    }

    function reservationKey(reservation) {
        return [
            String(reservation.field || "").trim().toLocaleLowerCase("tr-TR"),
            normalizeDate(reservation.date),
            String(reservation.time || "").trim()
        ].join("|");
    }

    function saveReservations() {
        localStorage.setItem("greenfieldReservations", JSON.stringify(savedReservations));
    }

    savedReservations = savedReservations
        .filter(function (reservation) {
            return reservation && reservation.customer && reservation.field &&
                reservation.date && reservation.time;
        })
        .map(function (reservation) {
            return {
                customer: String(reservation.customer).trim(),
                field: String(reservation.field).trim(),
                date: normalizeDate(reservation.date),
                time: String(reservation.time).trim(),
                price: Number(reservation.price) || 0,
                status: normalizeStatus(reservation.status)
            };
        });

    // Eski kayıtları koruyarak aynı saha ve saat için yinelenen kayıtları ayıkla.
    const uniqueReservations = [];
    const seenReservations = new Set();

    savedReservations.forEach(function (reservation) {
        const key = reservationKey(reservation);
        if (!seenReservations.has(key)) {
            seenReservations.add(key);
            uniqueReservations.push(reservation);
        }
    });

    savedReservations = uniqueReservations;
    saveReservations();

    const modal = document.createElement("div");
    modal.className = "reservation-modal";
    modal.innerHTML = `
        <div class="reservation-modal-content">
            <button type="button" class="close-modal" aria-label="Kapat">&times;</button>
            <h2>Yeni Rezervasyon</h2>
            <p>Rezervasyon bilgilerini doldur.</p>
            <form id="new-reservation-form">
                <label for="customer-name">Müşteri Adı</label>
                <input type="text" id="customer-name" placeholder="Müşteri adı" required>

                <label for="field-name">Saha</label>
                <select id="field-name" required>
                    <option value="">Saha seç</option>
                    <option value="Saha 1">Saha 1</option>
                    <option value="Saha 2">Saha 2</option>
                    <option value="Saha 3">Saha 3</option>
                    <option value="Saha 4">Saha 4</option>
                </select>

                <label for="new-date">Tarih</label>
                <input type="date" id="new-date" min="${new Date().toISOString().slice(0, 10)}" required>

                <label for="reservation-time">Saat</label>
                <select id="reservation-time" required>
                    <option value="">Saat seç</option>
                    <option value="09:00 - 10:00">09:00 - 10:00</option>
                    <option value="10:00 - 11:00">10:00 - 11:00</option>
                    <option value="11:00 - 12:00">11:00 - 12:00</option>
                    <option value="12:00 - 13:00">12:00 - 13:00</option>
                    <option value="13:00 - 14:00">13:00 - 14:00</option>
                    <option value="14:00 - 15:00">14:00 - 15:00</option>
                    <option value="15:00 - 16:00">15:00 - 16:00</option>
                    <option value="16:00 - 17:00">16:00 - 17:00</option>
                    <option value="17:00 - 18:00">17:00 - 18:00</option>
                    <option value="18:00 - 19:00">18:00 - 19:00</option>
                    <option value="19:00 - 20:00">19:00 - 20:00</option>
                    <option value="20:00 - 21:00">20:00 - 21:00</option>
                    <option value="21:00 - 22:00">21:00 - 22:00</option>
                </select>

                <label for="reservation-price">Ücret (₺)</label>
                <input type="number" id="reservation-price" min="1" step="1" placeholder="Örn. 2000" required>
                <button type="submit">Rezervasyonu Kaydet</button>
            </form>
        </div>
    `;
    document.body.appendChild(modal);

    const reservationForm = modal.querySelector("#new-reservation-form");
    const detailModal = document.createElement("div");
    detailModal.className = "reservation-modal";
    detailModal.innerHTML = `
        <div class="reservation-modal-content detail-modal-content">
            <button type="button" class="close-modal" aria-label="Kapat">&times;</button>
            <h2>Rezervasyon Detayı</h2>
            <p>Rezervasyon bilgileri</p>
            <div id="detail-info"></div>
        </div>
    `;
    document.body.appendChild(detailModal);

    function closeModal(target) {
        target.classList.remove("active");
    }

    [modal, detailModal].forEach(function (element) {
        element.addEventListener("click", function (event) {
            if (event.target === element) closeModal(element);
        });
        element.querySelector(".close-modal").addEventListener("click", function () {
            closeModal(element);
        });
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            closeModal(modal);
            closeModal(detailModal);
        }
    });

    newReservationButton.addEventListener("click", function () {
        reservationForm.reset();
        modal.classList.add("active");
    });

    function createDetailRow(container, label, value) {
        const card = document.createElement("div");
        card.className = "detail-info-card";

        const heading = document.createElement("strong");
        heading.textContent = label;

        const content = document.createElement("span");
        content.textContent = value;

        card.appendChild(heading);
        card.appendChild(content);
        container.appendChild(card);
    }

    function showReservationDetails(reservation) {
        const detailInfo = detailModal.querySelector("#detail-info");
        detailInfo.innerHTML = "";

        createDetailRow(detailInfo, "Müşteri", reservation.customer);
        createDetailRow(detailInfo, "Saha", reservation.field);
        createDetailRow(detailInfo, "Tarih", formatDate(reservation.date));
        createDetailRow(detailInfo, "Saat", reservation.time);
        createDetailRow(
            detailInfo,
            "Ücret",
            "₺" + Number(reservation.price).toLocaleString("tr-TR")
        );
        createDetailRow(detailInfo, "Durum", reservation.status);

        const editButton = document.createElement("button");
        editButton.type = "button";
        editButton.className = "edit-reservation-button";
        editButton.textContent = "Rezervasyonu Düzenle";
        detailInfo.appendChild(editButton);

        editButton.addEventListener("click", function () {
            showEditForm(reservation);
        });

        detailModal.classList.add("active");
    }

    function showEditForm(reservation) {
        const detailInfo = detailModal.querySelector("#detail-info");
        detailInfo.innerHTML = `
            <form id="edit-reservation-form">
                <label for="edit-customer">Müşteri Adı</label>
                <input type="text" id="edit-customer" required>

                <label for="edit-field">Saha</label>
                <select id="edit-field" required>
                    <option value="Saha 1">Saha 1</option>
                    <option value="Saha 2">Saha 2</option>
                    <option value="Saha 3">Saha 3</option>
                    <option value="Saha 4">Saha 4</option>
                </select>

                <label for="edit-date">Tarih</label>
                <input type="date" id="edit-date" required>

                <label for="edit-time">Saat</label>
                <select id="edit-time" required>
                    <option value="09:00 - 10:00">09:00 - 10:00</option>
                    <option value="10:00 - 11:00">10:00 - 11:00</option>
                    <option value="11:00 - 12:00">11:00 - 12:00</option>
                    <option value="12:00 - 13:00">12:00 - 13:00</option>
                    <option value="13:00 - 14:00">13:00 - 14:00</option>
                    <option value="14:00 - 15:00">14:00 - 15:00</option>
                    <option value="15:00 - 16:00">15:00 - 16:00</option>
                    <option value="16:00 - 17:00">16:00 - 17:00</option>
                    <option value="17:00 - 18:00">17:00 - 18:00</option>
                    <option value="18:00 - 19:00">18:00 - 19:00</option>
                    <option value="19:00 - 20:00">19:00 - 20:00</option>
                    <option value="20:00 - 21:00">20:00 - 21:00</option>
                    <option value="21:00 - 22:00">21:00 - 22:00</option>
                </select>

                <label for="edit-price">Ücret (₺)</label>
                <input type="number" id="edit-price" min="1" step="1" required>

                <label for="edit-status">Rezervasyon Durumu</label>
                <select id="edit-status" required>
                    <option value="Bekliyor">Bekliyor</option>
                    <option value="Onaylandı">Onaylandı</option>
                    <option value="Tamamlandı">Tamamlandı</option>
                    <option value="İptal Edildi">İptal Edildi</option>
                </select>

                <button type="submit">Değişiklikleri Kaydet</button>
                <button type="button" id="cancel-edit">Vazgeç</button>
            </form>
        `;

        detailInfo.querySelector("#edit-customer").value = reservation.customer;
        detailInfo.querySelector("#edit-field").value = reservation.field;
        detailInfo.querySelector("#edit-date").value = normalizeDate(reservation.date);
        detailInfo.querySelector("#edit-time").value = reservation.time;
        detailInfo.querySelector("#edit-price").value = reservation.price;
        detailInfo.querySelector("#edit-status").value = reservation.status;

        detailInfo.querySelector("#cancel-edit").addEventListener("click", function () {
            showReservationDetails(reservation);
        });

        detailInfo.querySelector("#edit-reservation-form").addEventListener("submit", function (event) {
            event.preventDefault();

            const updated = {
                customer: detailInfo.querySelector("#edit-customer").value.trim(),
                field: detailInfo.querySelector("#edit-field").value,
                date: normalizeDate(detailInfo.querySelector("#edit-date").value),
                time: detailInfo.querySelector("#edit-time").value,
                price: Number(detailInfo.querySelector("#edit-price").value),
                status: normalizeStatus(detailInfo.querySelector("#edit-status").value)
            };

            if (!updated.customer || !updated.field || !updated.date ||
                !updated.time || updated.price <= 0) {
                alert("Lütfen tüm alanları doğru şekilde doldur.");
                return;
            }

            const duplicate = savedReservations.some(function (item) {
                return item !== reservation && reservationKey(item) === reservationKey(updated);
            });

            if (duplicate) {
                alert("Bu saha, tarih ve saat için başka bir rezervasyon bulunuyor.");
                return;
            }

            Object.assign(reservation, updated);
            saveReservations();
            renderReservations();
            closeModal(detailModal);
            alert("Rezervasyon başarıyla güncellendi.");
        });
    }

    function addReservationToTable(reservation) {
        const row = document.createElement("tr");
        row.dataset.date = normalizeDate(reservation.date);

        [
            reservation.customer,
            reservation.field,
            formatDate(reservation.date),
            reservation.time,
            "₺" + Number(reservation.price).toLocaleString("tr-TR"),
            reservation.status
        ].forEach(function (value) {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        const detailCell = document.createElement("td");
        const detailButton = document.createElement("button");
        detailButton.type = "button";
        detailButton.textContent = "Detay";
        detailButton.addEventListener("click", function () {
            showReservationDetails(reservation);
        });

        detailCell.appendChild(detailButton);
        row.appendChild(detailCell);
        reservationTable.appendChild(row);
    }

    function filterReservations() {
        const selectedDate = normalizeDate(dateFilter.value);
        const selectedStatus = statusFilter.value;

        reservationTable.querySelectorAll("tr[data-date]").forEach(function (row) {
            const rowDate = row.dataset.date || "";
            const rowStatus = row.cells[5].textContent.trim();
            const matchesDate = !selectedDate || rowDate === selectedDate;
            const matchesStatus = !selectedStatus || rowStatus === selectedStatus;
            row.style.display = matchesDate && matchesStatus ? "" : "none";
        });
    }

    function renderReservations() {
        reservationTable.innerHTML = "";

        if (savedReservations.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");
            cell.colSpan = 7;
            cell.textContent = "Henüz rezervasyon kaydı bulunmuyor.";
            row.appendChild(cell);
            reservationTable.appendChild(row);
            return;
        }

        savedReservations.forEach(addReservationToTable);
        filterReservations();
    }

    reservationForm.addEventListener("submit", function (event) {
        event.preventDefault();

        const reservation = {
            customer: modal.querySelector("#customer-name").value.trim(),
            field: modal.querySelector("#field-name").value,
            date: normalizeDate(modal.querySelector("#new-date").value),
            time: modal.querySelector("#reservation-time").value,
            price: Number(modal.querySelector("#reservation-price").value),
            status: "Bekliyor"
        };

        if (!reservation.customer || !reservation.field || !reservation.date ||
            !reservation.time || reservation.price <= 0) {
            alert("Lütfen tüm alanları doğru şekilde doldur.");
            return;
        }

        const duplicate = savedReservations.some(function (item) {
            return reservationKey(item) === reservationKey(reservation);
        });

        if (duplicate) {
            alert("Seçilen saha, tarih ve saat için başka bir rezervasyon zaten bulunuyor.");
            return;
        }

        savedReservations.push(reservation);
        saveReservations();
        renderReservations();
        reservationForm.reset();
        closeModal(modal);
        alert("Rezervasyon başarıyla kaydedildi.");
    });

    dateFilter.addEventListener("change", filterReservations);
    statusFilter.addEventListener("change", filterReservations);

    renderReservations();
})();
