import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api } from '../services/api';
import { SerialPortInfo, SystemStatus, WorkloadInfo } from '../types';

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
}

const BackendContext = createContext<BackendContextType | undefined>(undefined);

export const BackendProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isBackendOnline, setIsBackendOnline] = useState<boolean>(false);
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [ports, setPorts] = useState<SerialPortInfo[]>([]);
  const [workloads, setWorkloads] = useState<WorkloadInfo[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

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

  const connectHardware = async (port: string) => {
    setError(null);
    try {
      await api.connectHardware(port);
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
