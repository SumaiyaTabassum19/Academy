import next from 'eslint-config-next';

// eslint-config-next 16 default-exports a flat-config array, not a factory.
// Pinned to eslint 9: the config declares a >=9 peer but is not compatible with
// eslint 10's scope manager yet.
const config = [
  { ignores: ['.next/**', 'node_modules/**', 'next-env.d.ts', 'src/types/api.ts'] },
  ...next,
];

export default config;
