// Usuwa z paczki Windows pliki niepotrzebne KryptoPortfelowi, aby instalator był mniejszy.
// dxcompiler.dll / dxil.dll służą tylko WebGPU (D3D12), a SwiftShader/Vulkan – programowemu WebGL;
// aplikacja nie używa ani WebGPU, ani WebGL (Windows i tak ma własny zapasowy renderer WARP).
// d3dcompiler_47.dll jest częścią Windows 10/11 (System32), a Electron i tak wymaga Windows 10+.
const fs = require('fs');
const path = require('path');

exports.default = async (context) => {
  if (context.electronPlatformName !== 'win32') return;
  for (const f of ['dxcompiler.dll', 'dxil.dll', 'vk_swiftshader.dll', 'vk_swiftshader_icd.json', 'vulkan-1.dll', 'd3dcompiler_47.dll']) {
    const p = path.join(context.appOutDir, f);
    if (fs.existsSync(p)) fs.rmSync(p);
  }
};
