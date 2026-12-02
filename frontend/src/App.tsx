import React, { Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { BackendProvider } from './context/BackendContext';
import { AppLayout } from './components/layout/AppLayout';

const DashboardPage = React.lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage }))
);
const PredictorsPage = React.lazy(() =>
  import('./pages/PredictorsPage').then((m) => ({ default: m.PredictorsPage }))
);
const HardwarePage = React.lazy(() =>
  import('./pages/HardwarePage').then((m) => ({ default: m.HardwarePage }))
);
const RunnerPage = React.lazy(() =>
  import('./pages/RunnerPage').then((m) => ({ default: m.RunnerPage }))
);
const AnalyticsPage = React.lazy(() =>
  import('./pages/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage }))
);

const PageLoader: React.FC = () => (
  <div className="flex items-center justify-center h-64 text-slate-500 font-mono text-xs">
    <div className="flex items-center gap-2">
      <div className="w-4 h-4 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
      <span>Loading view...</span>
    </div>
  </div>
);

export const App: React.FC = () => {
  return (
    <BackendProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<AppLayout />}>
            <Route
              index
              element={
                <Suspense fallback={<PageLoader />}>
                  <DashboardPage />
                </Suspense>
              }
            />
            <Route
              path="predictors"
              element={
                <Suspense fallback={<PageLoader />}>
                  <PredictorsPage />
                </Suspense>
              }
            />
            <Route
              path="hardware"
              element={
                <Suspense fallback={<PageLoader />}>
                  <HardwarePage />
                </Suspense>
              }
            />
            <Route
              path="runner"
              element={
                <Suspense fallback={<PageLoader />}>
                  <RunnerPage />
                </Suspense>
              }
            />
            <Route
              path="analytics"
              element={
                <Suspense fallback={<PageLoader />}>
                  <AnalyticsPage />
                </Suspense>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </BackendProvider>
  );
};

export default App;
