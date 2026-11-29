// Firebase Web SDK configuration loaded dynamically from Firebase Hosting (/__/firebase/init.json)
import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithPopup,
  signOut,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";

let auth = null;
let authInitPromise = null;

function getGuestId() {
  let id = localStorage.getItem("opportunityops_guest_id");
  if (!id) {
    id = "student-" + Math.random().toString(36).slice(2, 10);
    localStorage.setItem("opportunityops_guest_id", id);
  }
  return id;
}

async function ensureAuth() {
  if (auth) return auth;
  if (!authInitPromise) {
    authInitPromise = (async () => {
      try {
        const res = await fetch("/__/firebase/init.json");
        if (!res.ok) return null;
        const config = await res.json();
        const app = initializeApp(config);
        auth = getAuth(app);
        return auth;
      } catch {
        return null;
      }
    })();
  }
  return authInitPromise;
}

export async function initAuth(onUserChanged) {
  const authInstance = await ensureAuth();
  if (!authInstance) {
    onUserChanged({ uid: getGuestId(), displayName: "Guest Student", isGuest: true });
    return;
  }
  onAuthStateChanged(authInstance, (user) => {
    if (user) {
      onUserChanged({
        uid: user.uid,
        displayName: user.displayName || user.email || "Signed-in Student",
        isGuest: false,
      });
    } else {
      onUserChanged({ uid: getGuestId(), displayName: "Guest Student", isGuest: true });
    }
  });
}

export async function loginWithGoogle() {
  const authInstance = await ensureAuth();
  if (!authInstance) throw new Error("Firebase Auth unavailable");
  const provider = new GoogleAuthProvider();
  return signInWithPopup(authInstance, provider);
}

export async function logoutUser() {
  if (!auth) return;
  return signOut(auth);
}
