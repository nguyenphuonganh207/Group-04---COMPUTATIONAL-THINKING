import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";

/**
 * Route table. To add a page:
 *   1. create src/pages/<Name>Page.jsx
 *   2. add a <Route> inside the ProtectedRoute group below
 *   3. add its API calls to src/api/ (they reuse the auth token automatically)
 */
export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<DashboardPage />} />
        {/* <Route path="/receipts" element={<ReceiptsPage />} /> */}
        {/* <Route path="/budget" element={<BudgetPage />} /> */}
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
