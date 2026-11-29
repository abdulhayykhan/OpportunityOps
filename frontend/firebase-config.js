// Firebase Web SDK configuration for OpportunityOps (optional Google Sign-In + Guest fallback)
import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithPopup,
  signOut,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";

const firebaseConfig = {
  apiKey: "AIzaSyDFp6jBuBqPi7AiyV1w6EAyQ55RnLFB8Hc",
  authDomain: "opportunityops.firebaseapp.com",
  projectId: "opportunityops",
  storageBucket: "opportunityops.firebasestorage.app",
  messagingSenderId: "1092790693842",
  appId: "1:1092790693842:web:ef42c3d0d980a85da1e20b",
};

let auth = null;
try {
  const app = initializeApp(firebaseConfig);
  auth = getAuth(app);
} catch (err) {
  console.warn("Firebase Auth init fallback:", err);
}

function getGuestId() {
  let id = localStorage.getItem("opportunityops_guest_id");
  if (!id) {
    id = "student-" + Math.random().toString(36).slice(2, 10);
    localStorage.setItem("opportunityops_guest_id", id);
  }
  return id;
}

export function initAuth(onUserChanged) {
  if (!auth) {
    onUserChanged({ uid: getGuestId(), displayName: "Guest Student", isGuest: true });
    return;
  }
  onAuthStateChanged(auth, (user) => {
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
  if (!auth) throw new Error("Firebase Auth unavailable");
  const provider = new GoogleAuthProvider();
  return signInWithPopup(auth, provider);
}

export async function logoutUser() {
  if (!auth) return;
  return signOut(auth);
}
