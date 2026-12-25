
import { useEffect, useMemo, useState, useRef } from "react";

import {
  Send,
  ShoppingBag,
  Utensils,
  Bot,
  User,
  Plus,
  MapPin,
  Clock,
  Sparkles,
  Search,
  Star,
  CheckCircle,
  ChefHat,
  Leaf,
  RefreshCw,
  X,
  ArrowRight
} from "lucide-react";

import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "";

const CUISINES = [
  "All",
  "South Indian",
  "North Indian",
  "Chinese",
  "Street Food",
  "Desserts",
  "Italian"
];

const QUICK_PROMPTS = [
  "Find restaurants",
  "Show my cart",
  "Suggest vegetarian food",
  "Show my menu"
];

function App() {
  const [token, setToken] = useState("");

  // Keep the latest token available to API requests.
  const tokenRef = useRef("");
  const sessionPromiseRef = useRef(null);

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hey! I'm Twiggy Genie 🍔 Welcome! Tell me what you're craving and I'll help you discover something delicious."
    }
  ]);

  const [input, setInput] = useState("");
  const [restaurants, setRestaurants] = useState([]);
  const [menu, setMenu] = useState([]);
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [cart, setCart] = useState([]);
  const [confirmation, setConfirmation] = useState(null);

  const [loading, setLoading] = useState(false);
  const [menuLoading, setMenuLoading] = useState(false);
  const [menuError, setMenuError] = useState("");
  const [searchText, setSearchText] = useState("");
  const [selectedCuisine, setSelectedCuisine] = useState("All");
  const [activeView, setActiveView] = useState("explore");

  const [profile] = useState({
    diet: "veg",
    allergens: [],
    city: "Bengaluru",
    budget: 5000
  });

  // CHAT

  function addMessage(role, text) {
    setMessages((previous) => [
      ...previous,
      { role, text, id: Date.now() + Math.random() }
    ]);
  }

  // AUTHENTICATION

  async function createSession() {
    // Prevent multiple simultaneous session requests.
    if (sessionPromiseRef.current) {
      return sessionPromiseRef.current;
    }

    sessionPromiseRef.current = (async () => {
      const response = await fetch(`${API_URL}/api/eval/token`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(profile)
      });

      const responseText = await response.text();

      let data;

      try {
        data = JSON.parse(responseText);
      } catch {
        throw new Error(
          `Invalid backend response. HTTP ${response.status}. Check that FastAPI is running.`
        );
      }

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not create your session."
        );
      }

      if (!data.access_token) {
        throw new Error("Backend did not return an access token.");
      }

      tokenRef.current = data.access_token;
      setToken(data.access_token);

      return data.access_token;
    })();

    try {
      return await sessionPromiseRef.current;
    } finally {
      sessionPromiseRef.current = null;
    }
  }

  async function getToken() {
    return tokenRef.current || await createSession();
  }

  // API HELPER

  async function apiRequest(endpoint, options = {}) {
    async function makeRequest(accessToken) {
      const headers = {
        ...(options.body && !(options.body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
        ...options.headers,
        Authorization: `Bearer ${accessToken}`
      };

      return fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers
      });
    }

    let accessToken = await getToken();

    let response = await makeRequest(accessToken);

    // If the token is invalid, create a fresh session.
    if (response.status === 401) {
      tokenRef.current = "";
      setToken("");

      accessToken = await createSession();

      // Retry the original request once.
      response = await makeRequest(accessToken);
    }

    const responseText = await response.text();

    let data = {};

    try {
      data = responseText ? JSON.parse(responseText) : {};
    } catch {
      throw new Error("The backend returned an invalid response.");
    }

    if (!response.ok) {
      throw new Error(
        data.detail ||
        data.message ||
        `Request failed: ${response.status}`
      );
    }

    return data;
  }

  // RESTAURANT SEARCH

  async function searchRestaurants() {
    const data = await apiRequest(
      `/api/restaurants/search?city=${encodeURIComponent(profile.city)}`
    );

    const restaurantList = Array.isArray(data.restaurants)
      ? data.restaurants
      : [];

    setRestaurants(restaurantList);
    setMenu([]);
    setSelectedRestaurant(null);
    setMenuError("");
    setConfirmation(null);
    setActiveView("explore");

    addMessage(
      "assistant",
      `I found ${data.total ?? restaurantList.length} restaurants in ${profile.city}! 🍽️ Select a restaurant to explore its menu.`
    );

    return data;
  }

  // RESTAURANT MENU

  async function getMenu(restaurant) {
    setMenuLoading(true);
    setMenuError("");
    setMenu([]);
    setSelectedRestaurant(restaurant);
    setActiveView("explore");

    try {
      const params = new URLSearchParams({
        diet: profile.diet,
        allergens: profile.allergens.join(",")
      });

      const data = await apiRequest(
        `/api/restaurants/${restaurant.id}/filtered-menu?${params.toString()}`
      );

      const dishes = Array.isArray(data.menu)
        ? data.menu
        : Array.isArray(data.dishes)
          ? data.dishes
          : [];

      setMenu(dishes);

      if (dishes.length === 0) {
        setMenuError("No suitable dishes were returned by the backend.");
      }

      addMessage(
        "assistant",
        `Here is the menu at ${restaurant.name}. I've filtered it according to your vegetarian preference. 🌱`
      );

      return data;
    } catch (error) {
      setMenuError(error.message);
      throw error;
    } finally {
      setMenuLoading(false);
    }
  }

  // CART

  async function loadCart() {
    const data = await apiRequest("/api/cart");

    setCart(Array.isArray(data.cart) ? data.cart : []);
    setActiveView("cart");

    return data;
  }

  async function addToCart(dish) {
    if (!selectedRestaurant) {
      throw new Error("Please select a restaurant first.");
    }

    await apiRequest("/api/cart/add", {
      method: "POST",
      body: JSON.stringify({
        restaurant_id: selectedRestaurant.id,
        dish_id: dish.id,
        quantity: 1
      })
    });

    await loadCart();

    setActiveView("explore");

    addMessage(
      "assistant",
      `${dish.name} has been added to your cart! 🛒`
    );
  }

  async function removeFromCart(dishId) {
    await apiRequest("/api/cart/remove", {
      method: "DELETE",
      body: JSON.stringify({
        dish_id: dishId
      })
    });

    await loadCart();
  }

  // ORDER PREVIEW

  async function previewOrder() {
    const data = await apiRequest("/api/orders/preview", {
      method: "POST"
    });

    setConfirmation(data);
    setActiveView("cart");

    addMessage(
      "assistant",
      `Your order preview is ready! Your total is ₹${data.total_amount}. Please review it before confirming.`
    );
  }

  // PLACE ORDER

  async function placeOrder() {
    if (!confirmation?.confirmation_id) {
      throw new Error("Please preview your order first.");
    }

    const data = await apiRequest("/api/orders/place", {
      method: "POST",
      body: JSON.stringify({
        confirmation_id: confirmation.confirmation_id,
        confirmed: true
      })
    });

    setConfirmation(null);
    setCart([]);

    addMessage(
      "assistant",
      `🎉 Your order has been placed successfully!\n\nOrder ID: ${data.order.order_id}\nRestaurant: ${data.order.restaurant}\nTotal: ₹${data.order.total_amount}`
    );

    await loadCart();
  }

  // ACTION HANDLERS

  async function runAction(action) {
    if (loading) return;

    setLoading(true);

    try {
      if (action === "restaurants") {
        await searchRestaurants();
      } else if (action === "cart") {
        await loadCart();
        addMessage("assistant", "Here is your latest cart summary. 🛍️");
      } else if (action === "preview") {
        await previewOrder();
      } else if (action === "explore") {
        setActiveView("explore");
      }
    } catch (error) {
      addMessage("assistant", `Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function handleRestaurantSelect(restaurant) {
    if (loading || menuLoading) return;

    setLoading(true);

    try {
      await getMenu(restaurant);
    } catch (error) {
      addMessage(
        "assistant",
        `Could not load the menu: ${error.message}`
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleDishAdd(dish) {
    if (loading) return;

    setLoading(true);

    try {
      await addToCart(dish);
    } catch (error) {
      addMessage("assistant", `Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function handleRemove(dishId) {
    if (loading) return;

    setLoading(true);

    try {
      await removeFromCart(dishId);
    } catch (error) {
      addMessage("assistant", `Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function handlePlaceOrder() {
    if (loading) return;

    setLoading(true);

    try {
      await placeOrder();
    } catch (error) {
      addMessage("assistant", `Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  // CHAT INTELLIGENCE

  async function handleSend(customText) {
    const text = (customText || input).trim();

    if (!text || loading) return;

    setInput("");
    addMessage("user", text);

    setLoading(true);

    try {
      const lower = text.toLowerCase();

      if (
        lower.includes("cart") ||
        lower.includes("basket")
      ) {
        await loadCart();

        addMessage(
          "assistant",
          "Here is everything in your cart. 🛒"
        );
      } else if (
        lower.includes("preview") ||
        lower.includes("checkout") ||
        lower.includes("order")
      ) {
        await previewOrder();
      } else if (
        lower.includes("menu") &&
        selectedRestaurant
      ) {
        await getMenu(selectedRestaurant);
      } else if (
        lower.includes("restaurant") ||
        lower.includes("food") ||
        lower.includes("hungry") ||
        lower.includes("search") ||
        lower.includes("find")
      ) {
        await searchRestaurants();
      } else if (
        lower.includes("menu") &&
        !selectedRestaurant
      ) {
        await searchRestaurants();

        addMessage(
          "assistant",
          "Choose a restaurant first, and I'll show you its menu!"
        );
      } else if (
        lower.includes("vegetarian") ||
        lower.includes("veg")
      ) {
        await searchRestaurants();

        addMessage(
          "assistant",
          "I'll help you explore vegetarian-friendly options. Your profile is currently set to vegetarian."
        );
      } else {
        addMessage(
          "assistant",
          "Try asking me to find restaurants, explore a menu, show your cart or preview your order. ✨"
        );
      }
    } catch (error) {
      addMessage("assistant", `Sorry! ${error.message}`);
    } finally {
      setLoading(false);
    }
  }

  // FILTER RESTAURANTS

  const filteredRestaurants = useMemo(() => {
    return restaurants.filter((restaurant) => {
      const name = (restaurant.name || "").toLowerCase();
      const cuisine = (restaurant.cuisine || "").toLowerCase();
      const search = searchText.toLowerCase();

      const matchesSearch =
        name.includes(search) ||
        cuisine.includes(search);

      const matchesCuisine =
        selectedCuisine === "All" ||
        cuisine.includes(selectedCuisine.toLowerCase());

      return matchesSearch && matchesCuisine;
    });
  }, [restaurants, searchText, selectedCuisine]);

  // CART TOTALS

  const cartTotal = cart.reduce(
    (total, item) => total + item.price * item.quantity,
    0
  );

  const cartCount = cart.reduce(
    (total, item) => total + item.quantity,
    0
  );

  // INITIAL LOAD

  useEffect(() => {
    async function initialize() {
      try {
        await createSession();
      } catch (error) {
        addMessage(
          "assistant",
          `Session could not start: ${error.message}`
        );
      }
    }

    initialize();
  }, []);

  // UI

  return (
    <div className="app">

      {/* SIDEBAR */}

      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Utensils size={23} />
          </div>

          <div>
            <h2>Twiggy Genie</h2>
            <span>Food ordering assistant</span>
          </div>
        </div>

        <div className="sidebar-section">
          <p className="section-label">DISCOVER</p>

          <button
            onClick={() => runAction("restaurants")}
            disabled={loading}
          >
            <Utensils size={18} />
            Restaurants
          </button>

          <button
            onClick={() => runAction("cart")}
            disabled={loading}
          >
            <ShoppingBag size={18} />
            My Cart
          </button>

          <button onClick={() => runAction("explore")}>
            <Sparkles size={18} />
            Genie Assistant
          </button>
        </div>

        <div className="profile-card">
          <div className="profile-avatar">
            <User size={20} />
          </div>

          <div>
            <strong>Guest User</strong>
            <span>{profile.city} · Vegetarian</span>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}

      <main className="main-content">

        <header className="topbar">
          <div>
            <h3>
              {activeView === "cart"
                ? "Your Shopping Cart"
                : "Genie Assistant"}
            </h3>

            <span className="online">
              <span className="online-dot"></span>

              {token
                ? "Connected and ready"
                : "Connecting..."}
            </span>
          </div>

          <button
            className="cart-button"
            onClick={() => runAction("cart")}
          >
            <ShoppingBag size={19} />
            Cart ({cartCount})
          </button>
        </header>

        <div className="workspace">

          {/* CHAT PANEL */}

          <section className="chat-panel">
            <div className="welcome">
              <div className="welcome-icon">
                <Sparkles size={26} />
              </div>

              <h1>Your food, your way.</h1>

              <p>
                Discover delicious food with your personal AI food assistant.
              </p>
            </div>

            <div className="messages">
              {messages.map((message, index) => (
                <div
                  key={message.id || index}
                  className={`message ${message.role}`}
                >
                  <div className="message-avatar">
                    {message.role === "assistant" ? (
                      <Bot size={18} />
                    ) : (
                      <User size={18} />
                    )}
                  </div>

                  <div className="message-content">
                    {message.text}
                  </div>
                </div>
              ))}

              {loading && (
                <div className="loading-text">
                  <Sparkles size={14} />
                  Genie is thinking...
                </div>
              )}
            </div>

            <div className="suggestions">
              {QUICK_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  onClick={() => {
                    if (prompt === "Find restaurants") {
                      runAction("restaurants");
                    } else if (prompt === "Show my cart") {
                      runAction("cart");
                    } else {
                      handleSend(prompt);
                    }
                  }}
                  disabled={loading}
                >
                  {prompt}
                </button>
              ))}
            </div>

            <div className="chat-input">
              <input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    handleSend();
                  }
                }}
                placeholder="Ask Genie what you'd like to eat..."
                disabled={loading}
              />

              <button
                onClick={() => handleSend()}
                disabled={loading || !input.trim()}
              >
                <Send size={19} />
              </button>
            </div>
          </section>

          {/* RIGHT PANEL */}

          <section className="results-panel">

            <div className="panel-heading">
              <h3>
                {activeView === "cart"
                  ? "Your Cart"
                  : "Explore food"}
              </h3>

              <span>
                Discover something delicious today
              </span>
            </div>

            {/* SELECTED RESTAURANT MENU */}

            {activeView === "explore" && selectedRestaurant && (
              <div
                className="menu-list"
                style={{
                  display: "block",
                  visibility: "visible",
                  opacity: 1,
                  width: "100%",
                  marginTop: 20,
                  padding: 15,
                  border: "1px solid #eee3dc",
                  borderRadius: 14,
                  background: "#fff"
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    marginBottom: 15
                  }}
                >
                  <div>
                    <h4 style={{ margin: 0 }}>
                      {selectedRestaurant.name} Menu
                    </h4>

                    <span
                      style={{
                        fontSize: 12,
                        color: "#888"
                      }}
                    >
                      {menu.length} dishes available
                    </span>
                  </div>

                  <button
                    className="cancel-button"
                    style={{
                      width: "auto",
                      margin: 0
                    }}
                    onClick={() => {
                      setSelectedRestaurant(null);
                      setMenu([]);
                      setMenuError("");
                    }}
                  >
                    <X size={14} />
                    Close
                  </button>
                </div>

                {menuLoading ? (
                  <p className="empty-cart">
                    Loading menu...
                  </p>
                ) : menuError ? (
                  <p className="empty-cart">
                    {menuError}
                  </p>
                ) : menu.length > 0 ? (
                  menu.map((dish) => (
                    <div
                      className="dish-card"
                      key={dish.id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 12,
                        padding: "13px 0",
                        borderBottom: "1px solid #f1ece8"
                      }}
                    >
                      <div className="dish-info">
                        <strong>{dish.name}</strong>

                        <span>
                          <Leaf size={12} color="#28a56b" />
                          {dish.veg_type} · {dish.prep_minutes} min
                        </span>

                        <b>₹{dish.price}</b>
                      </div>

                      <button
                        className="add-button"
                        onClick={() => handleDishAdd(dish)}
                        disabled={loading}
                      >
                        <Plus size={17} />
                        Add
                      </button>
                    </div>
                  ))
                ) : (
                  <p className="empty-cart">
                    No suitable dishes found for this profile.
                  </p>
                )}
              </div>
            )}

            {/* RESTAURANT DISCOVERY */}

            {activeView === "explore" && (
              <>
                <div style={{ marginTop: 20 }}>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 10
                    }}
                  >
                    <h4>Discover restaurants</h4>

                    <button
                      className="view-menu"
                      onClick={() => runAction("restaurants")}
                      disabled={loading}
                    >
                      <RefreshCw size={13} />
                      Refresh
                    </button>
                  </div>

                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 9,
                      border: "1px solid #eee3dc",
                      borderRadius: 12,
                      padding: "10px 13px",
                      marginTop: 10
                    }}
                  >
                    <Search size={17} color="#a39aa5" />

                    <input
                      value={searchText}
                      onChange={(event) => setSearchText(event.target.value)}
                      placeholder="Search restaurants or cuisines..."
                      style={{
                        width: "100%",
                        border: "none",
                        outline: "none",
                        fontSize: 12
                      }}
                    />
                  </div>

                  <div className="suggestions">
                    {CUISINES.map((cuisine) => (
                      <button
                        key={cuisine}
                        onClick={() => setSelectedCuisine(cuisine)}
                        style={{
                          background:
                            selectedCuisine === cuisine
                              ? "#ffeadc"
                              : "white",
                          borderColor:
                            selectedCuisine === cuisine
                              ? "#f3a579"
                              : "#f4d8c8"
                        }}
                      >
                        {cuisine}
                      </button>
                    ))}
                  </div>
                </div>

                {filteredRestaurants.length > 0 ? (
                  <div className="restaurant-list">
                    <h4>
                      Restaurants

                      <span
                        style={{
                          color: "#9a909b",
                          fontSize: 11,
                          marginLeft: 7
                        }}
                      >
                        ({filteredRestaurants.length})
                      </span>
                    </h4>

                    {filteredRestaurants.map((restaurant) => (
                      <div
                        className="restaurant-card"
                        key={restaurant.id}
                      >
                        <div className="restaurant-icon">
                          <ChefHat size={22} />
                        </div>

                        <div className="restaurant-info">
                          <strong>{restaurant.name}</strong>

                          <span>
                            <MapPin size={13} />
                            {restaurant.city} · {restaurant.cuisine}
                          </span>

                          <span>
                            <Star size={13} color="#ed9b37" />
                            {restaurant.rating}

                            <span
                              style={{
                                marginLeft: 7,
                                color: restaurant.is_open
                                  ? "#22a46b"
                                  : "#dc6a56"
                              }}
                            >
                              {restaurant.is_open
                                ? "Open"
                                : "Closed"}
                            </span>
                          </span>

                          <span>
                            <Clock size={13} />
                            {restaurant.open_hours}
                          </span>
                        </div>

                        <button
                          onClick={() => handleRestaurantSelect(restaurant)}
                          className="view-menu"
                          disabled={loading || !restaurant.is_open}
                        >
                          Menu
                        </button>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="empty-cart">
                    {restaurants.length === 0
                      ? "Click Find restaurants or ask Genie to discover food."
                      : "No restaurants match this search. Try another cuisine or name."}
                  </div>
                )}
              </>
            )}

            {/* CART */}

            {(activeView === "cart" || activeView === "explore") && (
              <div className="cart-section">
                <div className="cart-title">
                  <h4>Your Cart</h4>
                  <span>{cartCount} items</span>
                </div>

                {cart.length === 0 ? (
                  <p className="empty-cart">
                    Your cart is empty. Explore a menu to get started! 🍽️
                  </p>
                ) : (
                  <>
                    {cart.map((item, index) => (
                      <div
                        className="cart-item"
                        key={`${item.dish_id}-${index}`}
                      >
                        <div>
                          <strong>{item.name}</strong>
                          <span>Quantity: {item.quantity}</span>
                        </div>

                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: 9
                          }}
                        >
                          <b>
                            ₹{item.price * item.quantity}
                          </b>

                          <button
                            className="cancel-button"
                            style={{
                              width: "auto",
                              margin: 0,
                              padding: 7
                            }}
                            onClick={() => handleRemove(item.dish_id)}
                            disabled={loading}
                            title="Remove item"
                          >
                            <X size={14} />
                          </button>
                        </div>
                      </div>
                    ))}

                    <div className="cart-total">
                      <strong>Total</strong>
                      <strong>₹{cartTotal}</strong>
                    </div>

                    <button
                      className="checkout-button"
                      onClick={() => runAction("preview")}
                      disabled={loading}
                    >
                      Preview Order

                      <ArrowRight
                        size={16}
                        style={{
                          marginLeft: 7,
                          verticalAlign: "middle"
                        }}
                      />
                    </button>
                  </>
                )}
              </div>
            )}

            {/* ORDER CONFIRMATION */}

            {confirmation && (
              <div className="confirmation-card">
                <h4>
                  <CheckCircle
                    size={17}
                    color="#28a56b"
                    style={{ verticalAlign: "middle" }}
                  />
                  Review your order
                </h4>

                <p>
                  Restaurant:
                  <strong> {confirmation.restaurant}</strong>
                </p>

                <p>
                  Items:
                  <strong> {confirmation.total_items}</strong>
                </p>

                <p>
                  Total:
                  <strong> ₹{confirmation.total_amount}</strong>
                </p>

                <p className="confirmation-note">
                  Your order will only be placed after you confirm.
                </p>

                <button
                  className="checkout-button"
                  onClick={handlePlaceOrder}
                  disabled={loading}
                >
                  Confirm & Place Order
                </button>

                <button
                  className="cancel-button"
                  onClick={() => setConfirmation(null)}
                  disabled={loading}
                >
                  Cancel Preview
                </button>
              </div>
            )}

          </section>
        </div>
      </main>
    </div>
  );
}

export default App;
