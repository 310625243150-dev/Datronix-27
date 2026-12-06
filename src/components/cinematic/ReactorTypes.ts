export interface ReactorMotionState {
  /** 0..1 during The Awakening opening choreography */
  awakeningProgress: number;
  /** 0..1 particles converging from obsidian void into orbital neural ring */
  particleConvergence: number;
  /** 0..1 concentric metallic rings assembling around the crimson core */
  ringAssembly: number;
  /** 0..1 scroll-driven Gateway alignment and camera flight into About Datronix */
  gatewayProgress: number;
  /** Normalized pointer coordinates (-1..1) */
  pointerX: number;
  pointerY: number;
  /** 0..1 proximity illumination boost near canvas center */
  pointerProximity: number;
}

export const INITIAL_REACTOR_STATE: ReactorMotionState = {
  awakeningProgress: 1,
  particleConvergence: 1,
  ringAssembly: 1,
  gatewayProgress: 0,
  pointerX: 0,
  pointerY: 0,
  pointerProximity: 0,
};
