const REGISTRY = [
  {
    componentSetName: '圆形按钮',
    role: 'button',
    androidView: 'com.yangcong345.defaulttext.DefaultButton',
    composeName: 'Button',
    notes: 'Baseline mapping only. Component-specific oi-button-* tokens are not applied by default yet.',
  },
];

export function findComponentMapping(node) {
  return REGISTRY.find((entry) => entry.componentSetName === node.componentSetName) ?? null;
}

export function registeredComponents() {
  return REGISTRY.map((entry) => ({ ...entry }));
}
