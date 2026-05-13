/* Brothers Tech & Security — Main JS */

// ── Flash auto-dismiss ─────────────────────────────────────────
document.querySelectorAll('.alert').forEach(el => {
  el.addEventListener('click', () => el.remove());
  setTimeout(() => {
    el.style.transition = 'opacity 0.4s, transform 0.4s';
    el.style.opacity = '0'; el.style.transform = 'translateX(20px)';
    setTimeout(() => el.remove(), 400);
  }, 4000);
});

// ── Mobile nav toggle ──────────────────────────────────────────
const toggle = document.querySelector('.nav-toggle');
const navLinks = document.querySelector('.nav-links');
if (toggle && navLinks) {
  toggle.addEventListener('click', () => {
    navLinks.classList.toggle('open');
    navLinks.style.cssText = navLinks.classList.contains('open')
      ? 'display:flex;flex-direction:column;position:absolute;top:68px;left:0;right:0;background:#0d1117;border-bottom:1px solid #1e2d3d;padding:16px;gap:4px;z-index:999'
      : '';
  });
}

// ── FAQ Accordion ──────────────────────────────────────────────
document.querySelectorAll('.faq-question').forEach(btn => {
  btn.addEventListener('click', () => {
    const item = btn.closest('.faq-item');
    const isOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item').forEach(i => i.classList.remove('open'));
    if (!isOpen) item.classList.add('open');
  });
});

// ── Scroll reveal ──────────────────────────────────────────────
const observer = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible'); });
}, { threshold: 0.1 });
document.querySelectorAll('.reveal').forEach(el => observer.observe(el));

// ── Confirm delete ─────────────────────────────────────────────
document.querySelectorAll('.confirm-delete').forEach(btn => {
  btn.addEventListener('click', e => {
    if (!confirm('Are you sure? This cannot be undone.')) e.preventDefault();
  });
});

// ── Animated counter ──────────────────────────────────────────
function animateCounter(el) {
  const target = parseInt(el.dataset.target || el.textContent);
  let start = 0;
  const duration = 1500;
  const step = (timestamp) => {
    if (!start) start = timestamp;
    const progress = Math.min((timestamp - start) / duration, 1);
    el.textContent = Math.floor(progress * target).toLocaleString();
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

const counterObserver = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (e.isIntersecting && !e.target.dataset.animated) {
      e.target.dataset.animated = '1';
      animateCounter(e.target);
    }
  });
}, { threshold: 0.5 });
document.querySelectorAll('[data-counter]').forEach(el => counterObserver.observe(el));

// ── Password strength ─────────────────────────────────────────
const pwInput = document.getElementById('password');
const strengthBar = document.getElementById('strength-bar');
const strengthText = document.getElementById('strength-text');
if (pwInput && strengthBar) {
  pwInput.addEventListener('input', () => {
    const val = pwInput.value;
    let score = 0;
    if (val.length >= 8) score++;
    if (/[A-Z]/.test(val)) score++;
    if (/[0-9]/.test(val)) score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;
    const colors = ['#ff3355','#ff8c00','#ffb700','#00ff88'];
    const labels = ['Weak','Fair','Good','Strong'];
    const pct    = [(25),(50),(75),(100)];
    strengthBar.style.width   = (pct[score-1] || 0) + '%';
    strengthBar.style.background = colors[score-1] || '#1e2d3d';
    if (strengthText) strengthText.textContent = score > 0 ? labels[score-1] : '';
  });
}

// ── Ticket copy ───────────────────────────────────────────────
document.querySelectorAll('.copy-ticket').forEach(btn => {
  btn.addEventListener('click', () => {
    navigator.clipboard.writeText(btn.dataset.ticket).then(() => {
      const orig = btn.textContent;
      btn.textContent = 'Copied!';
      setTimeout(() => btn.textContent = orig, 1500);
    });
  });
});

// ── Typing effect for hero ────────────────────────────────────
const typeEl = document.getElementById('typing-text');
if (typeEl) {
  const words = ['Repairs','Security','Networking','Solutions','Excellence'];
  let wi = 0, ci = 0, deleting = false;
  const type = () => {
    const word = words[wi];
    typeEl.textContent = deleting ? word.slice(0, ci--) : word.slice(0, ci++);
    if (!deleting && ci > word.length) { deleting = true; setTimeout(type, 1800); return; }
    if (deleting && ci < 0) { deleting = false; wi = (wi + 1) % words.length; ci = 0; }
    setTimeout(type, deleting ? 60 : 110);
  };
  type();
}

// ── Toast helper (callable from forms) ────────────────────────
function showToast(msg, type='info') {
  const container = document.querySelector('.flash-container') || (() => {
    const d = document.createElement('div');
    d.className = 'flash-container';
    document.body.appendChild(d);
    return d;
  })();
  const alert = document.createElement('div');
  alert.className = `alert alert-${type}`;
  alert.textContent = msg;
  container.appendChild(alert);
  setTimeout(() => alert.remove(), 4000);
}



// ── Edit User Modal (Admin Users Page) ─────────────────────────
(function () {
  const modal = document.getElementById('editUserModal');
  const form  = document.getElementById('editUserForm');

  // Stop if modal doesn't exist on page
  if (!modal || !form) return;

  const closeBtn = document.getElementById('closeModal');

  // OPEN MODAL + POPULATE DATA
  document.querySelectorAll('.edit-user-btn').forEach(btn => {
    btn.addEventListener('click', () => {

      // Fill inputs
      document.getElementById('edit-id').value     = btn.dataset.id;
      document.getElementById('edit-first').value  = btn.dataset.first || '';
      document.getElementById('edit-last').value   = btn.dataset.last || '';
      document.getElementById('edit-email').value  = btn.dataset.email || '';
      document.getElementById('edit-phone').value  = btn.dataset.phone || '';
      document.getElementById('edit-role').value   = btn.dataset.role || 'client';

      // Handle booleans safely
      document.getElementById('edit-verified').value =
        (btn.dataset.verified === 'True' || btn.dataset.verified === '1') ? '1' : '0';

      const activeField = document.getElementById('edit-active');
      if (activeField) {
        activeField.value =
          (btn.dataset.active === 'True' || btn.dataset.active === '1') ? '1' : '0';
      }

      // Set dynamic form action
      form.action = `/admin/users/update/${btn.dataset.id}`;

      // Show modal
      modal.classList.add('show');
    });
  });

  // CLOSE BUTTON
  if (closeBtn) {
    closeBtn.addEventListener('click', () => {
      modal.classList.remove('show');
    });
  }

  // CLICK OUTSIDE TO CLOSE
  modal.addEventListener('click', (e) => {
    if (e.target === modal) {
      modal.classList.remove('show');
    }
  });

  // ESC KEY CLOSE
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal.classList.contains('show')) {
      modal.classList.remove('show');
    }
  });

})();












document.addEventListener('DOMContentLoaded', () => {

  const sidebar = document.querySelector('.dash-sidebar');
  const main = document.querySelector('.dash-main');

  if (!sidebar) return;

  /* ── BUTTON ── */
  let btn = document.querySelector('.sidebar-toggle');

  if (!btn) {
    btn = document.createElement('button');
    btn.className = 'sidebar-toggle';
    btn.innerHTML = '☰';
    document.body.appendChild(btn);
  }

  /* ── BACKDROP ── */
  let backdrop = document.querySelector('.sidebar-backdrop');

  if (!backdrop) {
    backdrop = document.createElement('div');
    backdrop.className = 'sidebar-backdrop';
    document.body.appendChild(backdrop);
  }

  /* ───────────────── STATE HELPERS ───────────────── */

  function lockScroll() {
    document.body.style.overflow = 'hidden';
    document.body.style.touchAction = 'none';
  }

  function unlockScroll() {
    document.body.style.overflow = '';
    document.body.style.touchAction = '';
  }

  function openSidebar() {
    sidebar.classList.add('open');
    backdrop.classList.add('show');
    btn.classList.add('active');
    btn.innerHTML = '✕';
    lockScroll();
  }

  function closeSidebar() {
    sidebar.classList.remove('open');
    backdrop.classList.remove('show');
    btn.classList.remove('active');
    btn.innerHTML = '☰';
    unlockScroll();
  }

  function toggleSidebar() {
    sidebar.classList.contains('open') ? closeSidebar() : openSidebar();
  }

  /* ───────────────── EVENTS ───────────────── */

  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    toggleSidebar();
  });

  backdrop.addEventListener('click', closeSidebar);

  /* close ONLY on mobile main click (prevents desktop annoyance) */
  if (main) {
    main.addEventListener('click', () => {
      if (window.innerWidth <= 768) closeSidebar();
    });
  }

  document.addEventListener('click', (e) => {
    if (
      sidebar.classList.contains('open') &&
      !sidebar.contains(e.target) &&
      !btn.contains(e.target)
    ) {
      closeSidebar();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeSidebar();
  });

  /* ───────────────── SWIPE (IMPROVED) ───────────────── */

  let startX = null;

  document.addEventListener('touchstart', (e) => {
    if (e.touches.length > 1) return;
    startX = e.touches[0].clientX;
  }, { passive: true });

  document.addEventListener('touchend', (e) => {
    if (startX === null) return;

    const endX = e.changedTouches[0].clientX;
    const diff = endX - startX;

    // swipe right (from edge only)
    if (diff > 80 && startX < 40) {
      openSidebar();
    }

    // swipe left
    if (diff < -80) {
      closeSidebar();
    }

    startX = null;
  });

  /* ───────────────── RESIZE SAFETY ───────────────── */

  window.addEventListener('resize', () => {
    if (window.innerWidth > 768) {
      closeSidebar();
      unlockScroll();
    }
  });

});

/* ───────────────── edit buttons ───────────────── */

function openEditModal(id, name, icon, price, description) {

  document.getElementById('edit_service_id').value = id;
  document.getElementById('edit_name').value = name;
  document.getElementById('edit_icon').value = icon;
  document.getElementById('edit_price').value = price;
  document.getElementById('edit_description').value = description;

  document.getElementById('editServiceModal')
    .classList.add('show');
}

function closeEditModal() {

  document.getElementById('editServiceModal')
    .classList.remove('show');
}

/* CLOSE WHEN CLICKING OUTSIDE */
window.addEventListener('click', function(e){

  const modal = document.getElementById('editServiceModal');

  if(e.target === modal){
    closeEditModal();
  }

});
