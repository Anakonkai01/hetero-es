import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router';
import { LoadingState } from '../components/common/LoadingState';
import { AppLayout } from '../components/layout/AppLayout';
import { RequireSession } from '../components/layout/RequireSession';
import { HomePage } from '../pages/HomePage';
import { useSession } from './session';
import { getRuntimeConfig } from './runtimeConfig';
const ProfilePage = lazy(() => import('../pages/ProfilePage').then((module) => ({ default: module.ProfilePage })));
const MyWorkersPage = lazy(() =>
  import('../pages/MyWorkersPage').then((module) => ({ default: module.MyWorkersPage })),
);
const WorkspaceListPage = lazy(() =>
  import('../pages/WorkspaceListPage').then((module) => ({ default: module.WorkspaceListPage })),
);
const ExperimentDetailPage = lazy(() =>
  import('../pages/ExperimentDetailPage').then((module) => ({ default: module.ExperimentDetailPage })),
);
const ExperimentsPage = lazy(() =>
  import('../pages/ExperimentsPage').then((module) => ({ default: module.ExperimentsPage })),
);
const NotFoundPage = lazy(() => import('../pages/NotFoundPage').then((module) => ({ default: module.NotFoundPage })));
const WorkerDetailPage = lazy(() =>
  import('../pages/WorkerDetailPage').then((module) => ({ default: module.WorkerDetailPage })),
);
const LoginPage = lazy(() => import('../pages/LoginPage').then((module) => ({ default: module.LoginPage })));
const WorkspaceDetailRoute = lazy(() =>
  import('../pages/WorkspaceDetailRoute').then((module) => ({ default: module.WorkspaceDetailRoute })),
);
const RegisterPage = lazy(() => import('../pages/RegisterPage').then((module) => ({ default: module.RegisterPage })));
const LabOperationsPage = lazy(() =>
  import('../pages/LabOperationsPage').then((module) => ({ default: module.LabOperationsPage })),
);
const InstallPage = lazy(() => import('../pages/InstallPage').then((module) => ({ default: module.InstallPage })));
const ComparePage = lazy(() => import('../pages/ComparePage').then((module) => ({ default: module.ComparePage })));
export function AppRouter() {
  return (
    <Suspense fallback={<LoadingState />}>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/install" element={<InstallPage />} />
        {
          <Route
            path="/register"
            element={getRuntimeConfig().authMode === 'oidc' ? <Navigate to="/login" replace /> : <RegisterPage />}
          />
        }
        <Route element={<RequireSession />}>
          <Route element={<AppLayout />}>
            <Route path="/workspace" element={<WorkspaceListPage />} />
            <Route path="/workspace/current" element={<ActiveWorkspaceRedirect />} />
            <Route path="/workspace/:workspaceId" element={<WorkspaceDetailRoute />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/operations" element={<LabOperationsPage />} />
            <Route path="/scheduling" element={<Navigate to="/experiments" replace />} />

            <Route path="/workers" element={<MyWorkersPage />} />
            {/* Worker CLIs print <lab>/devices for pairing codes */}
            <Route path="/devices" element={<Navigate to="/workers?view=mine" replace />} />
            <Route path="/workers/:workerId" element={<WorkerDetailPage />} />
            <Route path="/experiments" element={<ExperimentsPage />} />
            <Route path="/experiments/compare" element={<ComparePage />} />
            <Route path="/experiments/:experimentId" element={<ExperimentDetailPage />} />

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Routes>
    </Suspense>
  );
}
function ActiveWorkspaceRedirect() {
  const { workspace } = useSession();
  return <Navigate to={workspace ? `/workspace/${workspace.workspaceId}` : '/workspace'} replace />;
}
