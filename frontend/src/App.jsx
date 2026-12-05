import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import DashboardPage from "./pages/DashboardPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";
import BudgetsPage from "./pages/BudgetsPage.jsx";
import AllReceiptsPage from "./pages/AllReceiptsPage.jsx";
import AddReceiptPage from "./AddNewReceipt/AddReceiptPage.jsx";
import ReceiptReviewPage from "./AddNewReceipt/ReceiptReviewPage.jsx";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/receipts" element={<AllReceiptsPage />} />
        <Route path="/receipts/new" element={<AddReceiptPage />} />
        <Route path="/receipts/new/review" element={<ReceiptReviewPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/budgets" element={<BudgetsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
