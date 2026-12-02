/**
 * Campus Canteen Pre-Order Management System
 * Interactive Micro-interactions, Web Audio Chime, Voice Token Calling,
 * Video Reel Modal, Flying Cart Animation, and Live Queue Tracking
 */

document.addEventListener('DOMContentLoaded', function () {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // CSRF Helper
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
    const csrftoken = getCookie('csrftoken');

    // -------------------------------------------------------------
    // WEB AUDIO API SYNTHESIZER: Bell / Counter Ding Sound
    // Pure Vanilla JS - 0 external audio files needed!
    // -------------------------------------------------------------
    let audioEnabled = localStorage.getItem('canteen_audio_enabled') !== 'false'; // default true

    window.playCounterChime = function () {
        if (!audioEnabled) return;
        try {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (!AudioCtx) return;
            const ctx = new AudioCtx();

            const osc = ctx.createOscillator();
            const gain = ctx.createGain();

            osc.type = 'sine';
            // Dual chime notes
            osc.frequency.setValueAtTime(659.25, ctx.currentTime); // E5
            osc.frequency.setValueAtTime(880.00, ctx.currentTime + 0.12); // A5

            gain.gain.setValueAtTime(0.25, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.7);

            osc.connect(gain);
            gain.connect(ctx.destination);

            osc.start();
            osc.stop(ctx.currentTime + 0.75);
        } catch (e) {
            console.log('Audio chime info:', e);
        }
    };

    // Voice announcement using SpeechSynthesis API
    window.announceToken = function (token, counter = "Counter 1") {
        if (!audioEnabled || !('speechSynthesis' in window)) return;
        try {
            window.speechSynthesis.cancel(); // Stop any pending speech
            const text = `Order Token ${token}, please collect your hot meal at ${counter}.`;
            const utterance = new SpeechSynthesisUtterance(text);
            utterance.rate = 1.0;
            utterance.pitch = 1.05;
            window.speechSynthesis.speak(utterance);
        } catch (e) {
            console.log('Voice announcement info:', e);
        }
    };

    // Audio Toggle Handler
    const audioToggleBtn = document.getElementById('globalAudioToggle');
    if (audioToggleBtn) {
        function updateAudioBtnUI() {
            if (audioEnabled) {
                audioToggleBtn.classList.add('active');
                audioToggleBtn.innerHTML = '<i class="bi bi-volume-up-fill text-primary"></i> <span class="d-none d-sm-inline">Sound: ON</span>';
            } else {
                audioToggleBtn.classList.remove('active');
                audioToggleBtn.innerHTML = '<i class="bi bi-volume-mute text-muted"></i> <span class="d-none d-sm-inline">Sound: OFF</span>';
            }
        }
        updateAudioBtnUI();

        audioToggleBtn.addEventListener('click', function () {
            audioEnabled = !audioEnabled;
            localStorage.setItem('canteen_audio_enabled', audioEnabled ? 'true' : 'false');
            updateAudioBtnUI();
            if (audioEnabled) {
                window.playCounterChime();
                window.showToast('Audio & Voice Chimes Enabled!', 'success');
            } else {
                window.showToast('Audio Alerts Muted', 'warning');
            }
        });
    }

    // Toast Notification Helper
    window.showToast = function (message, type = 'success') {
        const toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) return;

        const toastId = 'toast-' + Date.now();
        const icon = type === 'success' ? 'bi-check-circle-fill text-success' : (type === 'warning' ? 'bi-exclamation-circle-fill text-warning' : 'bi-exclamation-triangle-fill text-danger');

        const toastHtml = `
            <div id="${toastId}" class="toast align-items-center border-0 shadow-lg mb-2" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="d-flex">
                    <div class="toast-body d-flex align-items-center gap-2">
                        <i class="bi ${icon} fs-5"></i>
                        <span class="fw-semibold text-dark">${message}</span>
                    </div>
                    <button type="button" class="btn-close me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
            </div>
        `;
        toastContainer.insertAdjacentHTML('beforeend', toastHtml);
        const toastEl = document.getElementById(toastId);
        const bsToast = new bootstrap.Toast(toastEl, { delay: 3500 });
        bsToast.show();
        toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
    };

    // -------------------------------------------------------------
    // FLYING FOOD PARTICLE ANIMATION TO CART
    // -------------------------------------------------------------
    function animateFlyToCart(startElem) {
        const cartIcon = document.querySelector('.cart-count-badge') || document.querySelector('a[href*="cart"]');
        if (!cartIcon || !startElem) return;

        const startRect = startElem.getBoundingClientRect();
        const cartRect = cartIcon.getBoundingClientRect();

        const particle = document.createElement('div');
        particle.className = 'flying-particle';
        particle.innerHTML = '<i class="bi bi-bag-check-fill"></i>';
        particle.style.left = `${startRect.left + startRect.width / 2 - 16}px`;
        particle.style.top = `${startRect.top + startRect.height / 2 - 16}px`;
        document.body.appendChild(particle);

        requestAnimationFrame(() => {
            particle.style.left = `${cartRect.left}px`;
            particle.style.top = `${cartRect.top}px`;
            particle.style.transform = 'scale(0.3) rotate(360deg)';
            particle.style.opacity = '0.4';
        });

        setTimeout(() => {
            particle.remove();
            cartIcon.classList.add('animate__animated', 'animate__rubberBand');
            setTimeout(() => cartIcon.classList.remove('animate__animated', 'animate__rubberBand'), 1000);
        }, 700);
    }

    // 1. AJAX Add to Cart
    document.querySelectorAll('.ajax-add-to-cart').forEach(form => {
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            const submitBtn = this.querySelector('button[type="submit"]');
            const originalContent = submitBtn ? submitBtn.innerHTML : '';
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status"></span> Adding...';
            }

            const formData = new FormData(this);
            const actionUrl = this.getAttribute('action');

            fetch(actionUrl, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrftoken,
                },
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    // Trigger flying particle animation
                    if (submitBtn) animateFlyToCart(submitBtn);

                    // Play pleasant chime
                    window.playCounterChime();

                    // Update navbar badge
                    const cartBadges = document.querySelectorAll('.cart-count-badge');
                    cartBadges.forEach(badge => {
                        badge.textContent = data.cart_count;
                        badge.classList.remove('d-none');
                    });
                    window.showToast(data.message, 'success');

                    if (submitBtn) {
                        submitBtn.innerHTML = '<i class="bi bi-check2"></i> Added!';
                        submitBtn.classList.replace('btn-primary', 'btn-success');
                        setTimeout(() => {
                            submitBtn.innerHTML = originalContent;
                            submitBtn.classList.replace('btn-success', 'btn-primary');
                            submitBtn.disabled = false;
                        }, 1200);
                    }
                } else {
                    window.showToast(data.message || 'Could not add item to cart', 'error');
                    if (submitBtn) {
                        submitBtn.innerHTML = originalContent;
                        submitBtn.disabled = false;
                    }
                }
            })
            .catch(err => {
                console.error(err);
                if (submitBtn) {
                    submitBtn.innerHTML = originalContent;
                    submitBtn.disabled = false;
                }
                form.submit();
            });
        });
    });

    // 2. AJAX Cart Quantity Controls (+ / - / remove)
    document.querySelectorAll('.cart-qty-btn').forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const form = this.closest('form');
            const action = this.dataset.action;
            const inputAction = form.querySelector('input[name="action"]');
            if (inputAction) inputAction.value = action;

            const formData = new FormData(form);
            const actionUrl = form.getAttribute('action');
            const row = form.closest('tr') || form.closest('.cart-item-card');

            fetch(actionUrl, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrftoken,
                },
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    // Update badges
                    const cartBadges = document.querySelectorAll('.cart-count-badge');
                    cartBadges.forEach(badge => {
                        badge.textContent = data.cart_count;
                        if (data.cart_count === 0) badge.classList.add('d-none');
                    });

                    // Update Subtotal on Page
                    const subtotalEl = document.getElementById('cartSubtotal');
                    const totalEl = document.getElementById('cartTotal');
                    if (subtotalEl) subtotalEl.textContent = '₹' + data.subtotal.toFixed(2);
                    if (totalEl) totalEl.textContent = '₹' + data.subtotal.toFixed(2);

                    if (data.item_qty === 0) {
                        if (row) row.remove();
                        if (data.cart_count === 0) {
                            location.reload();
                        }
                    } else {
                        const qtySpan = form.querySelector('.item-qty-display');
                        const itemSubtotal = row ? row.querySelector('.item-subtotal-display') : null;
                        if (qtySpan) qtySpan.textContent = data.item_qty;
                        if (itemSubtotal) itemSubtotal.textContent = '₹' + data.item_subtotal.toFixed(2);
                    }
                } else if (data.status === 'warning') {
                    window.showToast(data.message, 'warning');
                } else {
                    location.reload();
                }
            })
            .catch(() => form.submit());
        });
    });

    // 3. AJAX Favourite Heart Toggle
    document.querySelectorAll('.ajax-fav-btn').forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const itemId = this.dataset.itemId;
            const toggleUrl = this.dataset.url;
            const icon = this.querySelector('i');

            fetch(toggleUrl, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrftoken,
                }
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    if (data.is_favorite) {
                        this.classList.add('is-fav');
                        if (icon) icon.className = 'bi bi-heart-fill text-danger';
                    } else {
                        this.classList.remove('is-fav');
                        if (icon) icon.className = 'bi bi-heart';
                    }
                    window.showToast(data.message, 'success');
                }
            })
            .catch(err => console.error(err));
        });
    });

    // 4. Video Reel Modal Preview Handler
    document.querySelectorAll('.video-preview-btn').forEach(btn => {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            const videoUrl = this.dataset.videoUrl;
            const title = this.dataset.title;
            const price = this.dataset.price;
            const prepTime = this.dataset.prep;
            const itemId = this.dataset.itemId;

            const modalTitle = document.getElementById('videoReelModalLabel');
            const modalVideo = document.getElementById('reelVideoPlayer');
            const modalPrice = document.getElementById('reelDishPrice');
            const modalPrep = document.getElementById('reelDishPrep');
            const modalForm = document.getElementById('reelAddToCartForm');

            if (modalTitle) modalTitle.textContent = `${title} (Kitchen Reel)`;
            if (modalPrice) modalPrice.textContent = `₹${price}`;
            if (modalPrep) modalPrep.textContent = `~${prepTime}m`;
            if (modalForm) modalForm.action = `/cart/add/${itemId}/`;

            if (modalVideo) {
                modalVideo.src = videoUrl;
                modalVideo.currentTime = 0;
                modalVideo.play().catch(() => {});
            }

            const reelModal = new bootstrap.Modal(document.getElementById('videoReelModal'));
            reelModal.show();
        });
    });

    // Pause video when modal is closed
    const videoReelModalEl = document.getElementById('videoReelModal');
    if (videoReelModalEl) {
        videoReelModalEl.addEventListener('hidden.bs.modal', function () {
            const modalVideo = document.getElementById('reelVideoPlayer');
            if (modalVideo) {
                modalVideo.pause();
                modalVideo.src = "";
            }
        });
    }

    // 5. Canteen Menu Stock Instant Toggle (Staff View)
    document.querySelectorAll('.item-stock-toggle').forEach(toggle => {
        toggle.addEventListener('change', function () {
            const itemId = this.dataset.itemId;
            const toggleUrl = this.dataset.url;
            const statusLabel = document.getElementById(`stock-status-${itemId}`);

            const formData = new FormData();
            formData.append('item_id', itemId);

            fetch(toggleUrl, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrftoken,
                },
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success') {
                    if (statusLabel) {
                        if (data.is_available) {
                            statusLabel.textContent = `In Stock (${data.stock_quantity})`;
                            statusLabel.className = 'badge bg-success';
                        } else {
                            statusLabel.textContent = 'Out of Stock';
                            statusLabel.className = 'badge bg-danger';
                        }
                    }
                    window.showToast(`${data.item_name} marked as ${data.is_available ? 'In Stock' : 'Out of Stock'}!`, 'success');
                }
            })
            .catch(err => {
                console.error(err);
                window.showToast('Could not update status', 'error');
            });
        });
    });

    // 6. Live Queue Tracking Poller on Order Detail & Success Pages
    const queueTrackerBox = document.getElementById('liveQueueTracker');
    if (queueTrackerBox) {
        const orderNumber = queueTrackerBox.dataset.orderNumber;
        const queueUrl = queueTrackerBox.dataset.queueUrl;

        function checkQueue() {
            fetch(queueUrl, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            })
            .then(res => res.json())
            .then(data => {
                const aheadEl = document.getElementById('queueOrdersAhead');
                const waitEl = document.getElementById('queueWaitTime');
                const statusBadgeEl = document.getElementById('orderStatusBadge');

                if (aheadEl) aheadEl.textContent = data.orders_ahead;
                if (waitEl) {
                    if (data.is_ready) {
                        waitEl.innerHTML = '<span class="text-success fw-bold">Ready for Pickup Now!</span>';
                    } else if (data.is_completed) {
                        waitEl.innerHTML = '<span class="text-muted">Handed Over & Completed</span>';
                    } else {
                        waitEl.textContent = `~${data.estimated_wait_mins} mins`;
                    }
                }

                if (statusBadgeEl && data.status_display) {
                    statusBadgeEl.textContent = data.status_display;
                    statusBadgeEl.className = `badge bg-${data.badge_color} fs-6 px-3 py-2`;
                }

                // If just marked ready, play chime & voice callout!
                if (data.is_ready && !queueTrackerBox.dataset.readyAlertFired) {
                    queueTrackerBox.dataset.readyAlertFired = 'true';
                    window.playCounterChime();
                    window.announceToken(data.order_token || orderNumber, "Counter 1");
                    window.showToast('🔔 Ding! Your food order is hot & ready at Counter 1!', 'success');
                    setTimeout(() => location.reload(), 2000);
                }
            })
            .catch(err => console.error(err));
        }

        // Poll every 8 seconds
        setInterval(checkQueue, 8000);
    }

    // 7. QR Scanner Verification Interface (Staff Counter View)
    const qrScanForm = document.getElementById('qrVerifyForm');
    if (qrScanForm) {
        qrScanForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const inputField = document.getElementById('qrScanInput');
            const scanData = inputField.value.trim();
            const resultBox = document.getElementById('qrScanResultBox');
            if (!scanData) return;

            const formData = new FormData();
            formData.append('scan_data', scanData);

            fetch(qrScanForm.getAttribute('action'), {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrftoken,
                },
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                if (resultBox) resultBox.classList.remove('d-none');
                const contentEl = document.getElementById('qrScanResultContent');

                if (data.status === 'success') {
                    window.playCounterChime();
                    window.announceToken(data.order_token, "Express Counter");

                    contentEl.innerHTML = `
                        <div class="alert alert-success d-flex align-items-center gap-3 p-3 rounded-4 mb-0 shadow-sm border-2 border-success">
                            <i class="bi bi-check-circle-fill display-4 text-success"></i>
                            <div>
                                <h5 class="fw-bold text-success mb-1">✓ Order Verified & Handed Over!</h5>
                                <div class="fw-bold fs-5 text-dark">Token: ${data.order_token} • Student: ${data.student_name} (${data.student_id})</div>
                                <div class="text-muted small">Items: ${data.items.join(', ')}</div>
                                <div class="badge bg-success mt-1">Payment: ${data.payment_method} (₹${data.total_amount}) - COMPLETE</div>
                            </div>
                        </div>
                    `;
                    inputField.value = '';
                    window.showToast(data.message, 'success');
                } else if (data.status === 'already_collected') {
                    contentEl.innerHTML = `
                        <div class="alert alert-warning d-flex align-items-center gap-3 p-3 rounded-4 mb-0">
                            <i class="bi bi-info-circle-fill display-4 text-warning"></i>
                            <div>
                                <h5 class="fw-bold mb-1">Notice: Already Handed Over</h5>
                                <div>Token: <strong>${data.order_token}</strong> (${data.student_name})</div>
                                <p class="mb-0 text-muted small">${data.message}</p>
                            </div>
                        </div>
                    `;
                    inputField.value = '';
                } else {
                    contentEl.innerHTML = `
                        <div class="alert alert-danger d-flex align-items-center gap-3 p-3 rounded-4 mb-0">
                            <i class="bi bi-x-circle-fill display-4 text-danger"></i>
                            <div>
                                <h5 class="fw-bold mb-1">Verification Failed</h5>
                                <p class="mb-0 text-danger">${data.message}</p>
                            </div>
                        </div>
                    `;
                }
            })
            .catch(err => {
                console.error(err);
                window.showToast('Error verifying QR code', 'error');
            });
        });
    }

    // 8. Auto Refresh for Live Kitchen Dashboard
    const kdsAutoRefresh = document.getElementById('kdsAutoRefresh');
    if (kdsAutoRefresh) {
        let intervalId = null;
        function setupPolling() {
            if (kdsAutoRefresh.checked) {
                intervalId = setInterval(() => {
                    if (!document.querySelector('form:focus-within') && !document.querySelector('.modal.show')) {
                        location.reload();
                    }
                }, 15000);
            } else {
                if (intervalId) clearInterval(intervalId);
            }
        }
        kdsAutoRefresh.addEventListener('change', setupPolling);
        setupPolling();
    }
});
