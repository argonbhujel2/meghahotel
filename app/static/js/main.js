/* Megha Hotel – Public JS */
(function () {
  "use strict";

  // Accessible mobile navigation drawer
  const toggle = document.querySelector(".nav-toggle");
  const links = document.querySelector(".nav-links");
  if (toggle && links) {
    const closeMenu = () => {
      links.classList.remove("open");
      toggle.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      document.body.classList.remove("nav-menu-open");
    };
    const openMenu = () => {
      links.classList.add("open");
      toggle.classList.add("is-open");
      toggle.setAttribute("aria-expanded", "true");
      document.body.classList.add("nav-menu-open");
    };
    toggle.setAttribute("aria-controls", "primary-navigation");
    toggle.setAttribute("aria-expanded", "false");
    links.id = "primary-navigation";
    toggle.addEventListener("click", () => {
      links.classList.contains("open") ? closeMenu() : openMenu();
    });
    links.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
    document.addEventListener("click", (event) => {
      if (!links.contains(event.target) && !toggle.contains(event.target)) closeMenu();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeMenu();
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 768) closeMenu();
    });
  }

  // Cart (localStorage)
  const CART_KEY = "megha_cart";

  function getCart() {
    try {
      return JSON.parse(localStorage.getItem(CART_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function saveCart(cart) {
    localStorage.setItem(CART_KEY, JSON.stringify(cart));
    updateCartBadge();
  }

  function updateCartBadge() {
    const cart = getCart();
    const count = cart.reduce((s, i) => s + (i.quantity || 1), 0);
    document.querySelectorAll("[data-cart-count]").forEach((el) => {
      el.textContent = count;
      el.style.display = count > 0 ? "inline-flex" : "none";
    });
  }

  window.MeghaCart = {
    get: getCart,
    save: saveCart,
    add(item) {
      const cart = getCart();
      const key = `${item.menu_item_id}-${item.variant_id || 0}-${(item.addon_ids || []).join(",")}`;
      const existing = cart.find((c) => c._key === key);
      if (existing) {
        existing.quantity += item.quantity || 1;
      } else {
        cart.push({ ...item, _key: key, quantity: item.quantity || 1 });
      }
      saveCart(cart);
      return cart;
    },
    remove(key) {
      saveCart(getCart().filter((c) => c._key !== key));
    },
    updateQty(key, qty) {
      const cart = getCart();
      const item = cart.find((c) => c._key === key);
      if (item) {
        item.quantity = Math.max(1, qty);
        saveCart(cart);
      }
    },
    clear() {
      saveCart([]);
    },
    total() {
      return getCart().reduce((s, i) => s + (i.unit_price_paisa + (i.addons_total || 0)) * i.quantity, 0);
    },
  };

  updateCartBadge();

  // Add to cart buttons
  document.querySelectorAll("[data-add-to-cart]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = parseInt(btn.dataset.itemId, 10);
      const name = btn.dataset.itemName;
      const price = parseInt(btn.dataset.itemPrice, 10);
      window.MeghaCart.add({
        menu_item_id: id,
        item_name: name,
        unit_price_paisa: price,
        quantity: 1,
        addon_ids: [],
        addons_total: 0,
      });
      btn.textContent = "Added ✓";
      setTimeout(() => { btn.textContent = "Add to Cart"; }, 1200);
    });
  });
})();
