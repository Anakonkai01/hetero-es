/** Synthetic, CPU-only enrollment data for isolated browser labs. */
export const fixtureDevice = {
  selfTest: {
    passed: true,
    gpuName: 'CPU fixture only',
    vramTotalMb: 1024,
    noiseVersion: 'pcg64_u32_to_f16_normal_quantile_v2',
    supportedNoiseEngines: {
      pcg64_u32_to_f16_normal_quantile_v2: 'e80f079ca06fd3e2fcae7b41583aedd8b407e65c196677d5da54c1dc6de02bb4',
    },
    gpuUUID: 'GPU-00000000-0000-4000-8000-000000000009',
    recipeVersions: [3],
    qualifiedModelHashes: ['f'.repeat(64)],
    compatibility: {
      recipeV3: {
        passed: true,
        repeatIdentical: true,
        modelManifestHash: 'f'.repeat(64),
        recipeHash: 'a'.repeat(64),
        parentSha256: 'b'.repeat(64),
        restoredSha256: 'b'.repeat(64),
        perturbedSha256: 'c'.repeat(64),
        outputsHash: 'd'.repeat(64),
      },
    },
  },
};
