import { HashRouter, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { HomePage } from './pages/HomePage';
import { DataSchemaPage } from './pages/DataSchemaPage';
import { ModulePage } from './pages/ModulePage';
import { ComparePage } from './pages/ComparePage';
import { InsightsPage } from './pages/InsightsPage';
import { ReportsPage } from './pages/ReportsPage';
import { WalkthroughPage } from './pages/WalkthroughPage';

export default function App() {
  return (
    <HashRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/data" element={<DataSchemaPage />} />
          <Route path="/batch" element={<ModulePage moduleId="batch" />} />
          <Route path="/distributed" element={<ModulePage moduleId="distributed" />} />
          <Route path="/realtime" element={<ModulePage moduleId="realtime" />} />
          <Route path="/compare" element={<ComparePage />} />
          <Route path="/insights" element={<InsightsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/walkthrough" element={<WalkthroughPage />} />
        </Routes>
      </Layout>
    </HashRouter>
  );
}
