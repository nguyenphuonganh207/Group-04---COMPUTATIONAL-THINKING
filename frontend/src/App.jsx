import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import ProtectedRoute from "./auth/ProtectedRoute.jsx";
import AppShell from "./components/AppShell.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import OverviewPage from "./pages/OverviewPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";
import BudgetsPage from "./pages/BudgetsPage.jsx";
import AllReceiptsPage from "./pages/AllReceiptsPage.jsx";
import AddReceiptPage from "./AddNewReceipt/AddReceiptPage.jsx";
import ReceiptReviewPage from "./AddNewReceipt/ReceiptReviewPage.jsx";

function OverviewWrapper() {
  const navigate = useNavigate();
  return <OverviewPage onNavigate={(target) => target === "add_receipt" && navigate("/receipts/new")} />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route path="/" element={<OverviewWrapper />} />
          <Route path="/receipts" element={<AllReceiptsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/budgets" element={<BudgetsPage />} />
          <Route path="/receipts/new" element={<AddReceiptPage />} />
          <Route path="/receipts/new/review" element={<ReceiptReviewPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}