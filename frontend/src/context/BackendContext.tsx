import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api } from '../services/api';
import { wsService } from '../services/websocket';
import { BranchStepEvent, SerialPortInfo, SystemStatus, WorkloadInfo, WsEvent } from '../types';

interface BackendContextType {
  isBackendOnline: boolean;
  status: SystemStatus | null;
  ports: SerialPortInfo[];
  workloads: WorkloadInfo[];
  isLoading: boolean;
  error: string | null;
  refreshStatus: () => Promise<void>;
  refreshPorts: () => Promise<void>;
  connectHardware: (port: string) => Promise<void>;
  initSimulation: () => Promise<void>;
  disconnect: () => Promise<void>;

  // Live experiment prediction and FSM telemetry
  latestStep: BranchStepEvent | null;
  latestFsmBits: string;
  isExperimentRunning: boolean;
  clearExperimentTelemetry: () => void;
}

const BackendContext = createContext<BackendContextType | undefined>(undefined);

export const BackendProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isBackendOnline, setIsBackendOnline] = useState<boolean>(false);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [ports, setPorts] = useState<SerialPortInfo[]>([]);
  const [workloads, setWorkloads] = useState<WorkloadInfo[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Live experiment state
  const [latestStep, setLatestStep] = useState<BranchStepEvent | null>(null);
  const [latestFsmBits, setLatestFsmBits] = useState<string>('100');
  const [isExperimentRunning, setIsExperimentRunning] = useState<boolean>(false);

  const refreshStatus = useCallback(async () => {
    try {
      const data = await api.getStatus();
      setStatus(data);
      setIsBackendOnline(true);
      setError(null);
    } catch (err: any) {
      setIsBackendOnline(false);
      setError(err.message || 'Cannot connect to backend server');
    }
  }, []);

  const refreshPorts = useCallback(async () => {
    try {
      const portList = await api.getPorts();
      setPorts(portList);
    } catch {
      // Ignore
    }
  }, []);

  const fetchInitialData = useCallback(async () => {
    setIsLoading(true);
    try {
      await refreshStatus();
      const [portList, workloadList] = await Promise.all([
        api.getPorts().catch(() => []),
        api.getWorkloads().catch(() => []),
      ]);
      setPorts(portList);
      setWorkloads(workloadList);
    } finally {
      setIsLoading(false);
    }
  }, [refreshStatus]);

  useEffect(() => {
    fetchInitialData();
    const interval = setInterval(refreshStatus, 4000);
    return () => clearInterval(interval);
  }, [fetchInitialData, refreshStatus]);

  // Connect to live experiment WebSocket for real-time telemetry streaming
  useEffect(() => {
    wsService.connect();

    const unsubscribe = wsService.subscribe((event: WsEvent) => {
      if (event.type === 'EXPERIMENT_INIT') {
        setIsExperimentRunning(true);
        setLatestStep(null);
        setLatestFsmBits(event.initial_fsm_state?.bits || '100');
      } else if (event.type === 'BRANCH_STEP') {
        setLatestStep(event);
        setLatestFsmBits(event.fsm_state_after.bits);
      } else if (event.type === 'EXPERIMENT_PAUSED') {
        setIsExperimentRunning(false);
      } else if (event.type === 'EXPERIMENT_RESUMED') {
        setIsExperimentRunning(true);
      } else if (event.type === 'EXPERIMENT_STOPPED' || event.type === 'EXPERIMENT_COMPLETE') {
        setIsExperimentRunning(false);
      } else if (event.type === 'EXPERIMENT_RESET') {
        setIsExperimentRunning(false);
        setLatestStep(null);
        setLatestFsmBits('100');
      }
    });

    return () => {
      unsubscribe();
    };
  }, []);

  const clearExperimentTelemetry = useCallback(() => {
    setLatestStep(null);
    setLatestFsmBits('100');
    setIsExperimentRunning(false);
  }, []);

  const connectHardware = async (port: string) => {
    setError(null);
    try {
      await api.connectHardware(port);
      clearExperimentTelemetry();
      await refreshStatus();
    } catch (err: any) {
      setError(err.message || 'Hardware connection failed');
      throw err;
    }
  };

  const initSimulation = async () => {
    setError(null);
    try {
      await api.initSimulation();
      clearExperimentTelemetry();
      await refreshStatus();
    } catch (err: any) {
      setError(err.message || 'Simulation initialization failed');
      throw err;
    }
  };

  const disconnect = async () => {
    setError(null);
    try {
      await api.disconnect();
      clearExperimentTelemetry();
      await refreshStatus();
    } catch (err: any) {
      setError(err.message || 'Disconnect failed');
      throw err;
    }
  };

  return (
    <BackendContext.Provider
      value={{
        isBackendOnline,
        status,
        ports,
        workloads,
        isLoading,
        error,
        refreshStatus,
        refreshPorts,
        connectHardware,
        initSimulation,
        disconnect,
        latestStep,
        latestFsmBits,
        isExperimentRunning,
        clearExperimentTelemetry,
      }}
    >
      {children}
    </BackendContext.Provider>
  );
};

export const useBackend = () => {
  const context = useContext(BackendContext);
  if (!context) {
    throw new Error('useBackend must be used within a BackendProvider');
  }
  return context;
};
