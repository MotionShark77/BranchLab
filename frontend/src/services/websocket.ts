/** WebSocket Client for BranchLab Live Experiment Streaming. */

import { WsEvent } from '../types';

export type WsEventListener = (event: WsEvent) => void;

export class ExperimentWebSocket {
  private ws: WebSocket | null = null;
  private listeners: Set<WsEventListener> = new Set();
  private reconnectTimer: any = null;
  private shouldReconnect: boolean = false;

  constructor() {}

  public connect(): Promise<void> {
    this.shouldReconnect = true;
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return Promise.resolve();
    }
    return new Promise((resolve) => {
      if (typeof window === 'undefined') {
        resolve();
        return;
      }
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/ws/experiment`;

      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        resolve();
      };

      this.ws.onmessage = (event) => {
        try {
          const parsed = JSON.parse(event.data) as WsEvent;
          this.notify(parsed);
        } catch {
          // Ignore invalid JSON
        }
      };

      this.ws.onclose = () => {
        this.ws = null;
        if (this.shouldReconnect) {
          clearTimeout(this.reconnectTimer);
          this.reconnectTimer = setTimeout(() => this.connect(), 2000);
        }
      };

      this.ws.onerror = () => {
        this.ws?.close();
      };
    });
  }

  public disconnect() {
    this.shouldReconnect = false;
    clearTimeout(this.reconnectTimer);
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  public subscribe(listener: WsEventListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notify(event: WsEvent) {
    this.listeners.forEach((fn) => fn(event));
  }

  public sendCommand(command: string, payload: Record<string, any> = {}) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ command, ...payload }));
    }
  }

  public start(params: {
    workload_id?: string;
    length?: number;
    delay?: number;
    seed?: number;
    custom_trace?: number[];
  }) {
    this.sendCommand('START', params);
  }

  public pause() {
    this.sendCommand('PAUSE');
  }

  public resume() {
    this.sendCommand('RESUME');
  }

  public step() {
    this.sendCommand('STEP');
  }

  public setDelay(delay: number) {
    this.sendCommand('SET_DELAY', { delay });
  }

  public stop() {
    this.sendCommand('STOP');
  }

  public reset() {
    this.sendCommand('RESET');
  }
}

export const wsService = new ExperimentWebSocket();
