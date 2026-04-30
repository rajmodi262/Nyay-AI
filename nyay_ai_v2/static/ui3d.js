// ========== THREE.JS — Cyber Court Background ==========
(function initWebGL() {
    const canvas = document.getElementById('cyberCanvas');
    if (!canvas) return;
    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
  
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 100);
    camera.position.set(0, 0, 6);
  
    // Ambient
    scene.add(new THREE.AmbientLight(0x0a0a0a, 0.5));
  
    // Gold spot from above-right
    const spot = new THREE.SpotLight(0xc8a44e, 0.4);
    spot.position.set(4, 6, 4);
    spot.angle = 0.5;
    spot.penumbra = 1;
    scene.add(spot);
  
    // Teal accent from below-left
    const tealLight = new THREE.PointLight(0x2dd4a8, 0.08, 15);
    tealLight.position.set(-4, -3, 2);
    scene.add(tealLight);
  
    // ---- Floating Geometric Particles ----
    const geoGroup = new THREE.Group();
    const shapes = [];
    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xc8a44e,
      metalness: 0.8,
      roughness: 0.2,
      transparent: true,
      opacity: 0.12,
      wireframe: true
    });
  
    for (let i = 0; i < 20; i++) {
      const gType = Math.random();
      let geo;
      if (gType < 0.33) geo = new THREE.OctahedronGeometry(0.15 + Math.random() * 0.2, 0);
      else if (gType < 0.66) geo = new THREE.TetrahedronGeometry(0.12 + Math.random() * 0.15, 0);
      else geo = new THREE.IcosahedronGeometry(0.1 + Math.random() * 0.15, 0);
  
      const mesh = new THREE.Mesh(geo, goldMat.clone());
      mesh.position.set(
        (Math.random() - 0.5) * 14,
        (Math.random() - 0.5) * 8,
        (Math.random() - 0.5) * 6 - 2
      );
      mesh.rotation.set(Math.random() * Math.PI, Math.random() * Math.PI, 0);
      mesh.userData = {
        rotSpeed: (Math.random() - 0.5) * 0.01,
        floatSpeed: 0.003 + Math.random() * 0.005,
        floatOffset: Math.random() * Math.PI * 2,
        baseY: mesh.position.y
      };
      geoGroup.add(mesh);
      shapes.push(mesh);
    }
    scene.add(geoGroup);
  
    // ---- Orbital rings ----
    for (let i = 0; i < 3; i++) {
      const ringGeo = new THREE.RingGeometry(2 + i * 0.8, 2.02 + i * 0.8, 64);
      const ringMat = new THREE.MeshBasicMaterial({
        color: 0xc8a44e,
        transparent: true,
        opacity: 0.03 - i * 0.005,
        side: THREE.DoubleSide
      });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.position.set(2, 0, -1);
      ring.rotation.x = Math.PI * 0.3 + i * 0.15;
      ring.rotation.y = i * 0.3;
      scene.add(ring);
    }
  
    // ---- Dust / Data particles ----
    const pCount = 150;
    const pGeo = new THREE.BufferGeometry();
    const pPos = new Float32Array(pCount * 3);
    const pVel = [];
    for (let i = 0; i < pCount; i++) {
      pPos[i * 3] = (Math.random() - 0.5) * 16;
      pPos[i * 3 + 1] = (Math.random() - 0.5) * 10;
      pPos[i * 3 + 2] = (Math.random() - 0.5) * 8 - 2;
      pVel.push((Math.random() - 0.5) * 0.002, 0.002 + Math.random() * 0.003, (Math.random() - 0.5) * 0.001);
    }
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({
      color: 0xc8a44e,
      size: 0.02,
      transparent: true,
      opacity: 0.25,
      sizeAttenuation: true
    });
    const pts = new THREE.Points(pGeo, pMat);
    scene.add(pts);
  
    // Mouse
    let mx = 0, my = 0;
    document.addEventListener('mousemove', e => {
      mx = (e.clientX / window.innerWidth - 0.5) * 2;
      my = (e.clientY / window.innerHeight - 0.5) * 2;
    });
  
    let t = 0;
    function animate() {
      requestAnimationFrame(animate);
      t += 0.008;
  
      // Shapes float & rotate
      shapes.forEach(s => {
        s.rotation.y += s.userData.rotSpeed;
        s.rotation.x += s.userData.rotSpeed * 0.5;
        s.position.y = s.userData.baseY + Math.sin(t * s.userData.floatSpeed * 60 + s.userData.floatOffset) * 0.3;
      });
  
      // Particles drift upward
      const pos = pts.geometry.attributes.position.array;
      for (let i = 0; i < pCount; i++) {
        pos[i * 3] += pVel[i * 3];
        pos[i * 3 + 1] += pVel[i * 3 + 1];
        pos[i * 3 + 2] += pVel[i * 3 + 2];
        if (pos[i * 3 + 1] > 5) pos[i * 3 + 1] = -5;
        if (Math.abs(pos[i * 3]) > 8) pVel[i * 3] *= -1;
      }
      pts.geometry.attributes.position.needsUpdate = true;
  
      // Camera sway
      camera.position.x += (mx * 0.4 - camera.position.x) * 0.015;
      camera.position.y += (-my * 0.2 - camera.position.y) * 0.015;
      camera.lookAt(0, 0, 0);
  
      renderer.render(scene, camera);
    }
    animate();
  
    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });

    // Theme Swap Listener
    window.addEventListener('nyay-theme-change', () => {
      const isLight = document.documentElement.getAttribute('data-theme') === 'light';
      const mainColor = isLight ? 0x9b2620 : 0xc8a44e; // Crimson vs Gold
      const ambientIntensity = isLight ? 0.8 : 0.5;
      
      scene.children.forEach(child => {
        if (child instanceof THREE.AmbientLight) {
          child.intensity = ambientIntensity;
        } else if (child instanceof THREE.SpotLight) {
          child.color.setHex(mainColor);
        } else if (child instanceof THREE.Group) { // Shapes
          child.children.forEach(mesh => {
            if (mesh.material) mesh.material.color.setHex(mainColor);
          });
        } else if (child instanceof THREE.Mesh) { // Rings
          if (child.material) child.material.color.setHex(mainColor);
        } else if (child instanceof THREE.Points) { // Particles
          if (child.material) child.material.color.setHex(mainColor);
        }
      });
    });
  })();
  
  // ========== CSS Data Streams ==========
  (function createDataStreams() {
    const container = document.getElementById('dataStreams');
    if (!container) return;
    const colors = ['#c8a44e', '#2dd4a8', '#c8a44e', '#e8c84e'];
    for (let i = 0; i < 20; i++) {
      const stream = document.createElement('div');
      stream.className = 'data-stream' + (Math.random() > 0.5 ? ' down' : '');
      const h = 60 + Math.random() * 200;
      stream.style.cssText = `
        --color: ${colors[Math.floor(Math.random() * colors.length)]};
        --dur: ${6 + Math.random() * 10}s;
        --delay: ${Math.random() * 8}s;
        left: ${50 + Math.random() * 50}%;
        height: ${h}px;
        opacity: ${0.05 + Math.random() * 0.12};
      `;
      container.appendChild(stream);
    }
  })();
  
  // ========== Hex Particles ==========
  (function createHexParticles() {
    const container = document.getElementById('hexParticles');
    if (!container) return;
    for (let i = 0; i < 12; i++) {
      const hex = document.createElement('div');
      hex.className = 'hex-particle';
      const size = 6 + Math.random() * 14;
      const dx = (Math.random() - 0.5) * 300;
      const dy = -(100 + Math.random() * 400);
      hex.style.cssText = `
        --dur: ${8 + Math.random() * 15}s;
        --delay: ${Math.random() * 10}s;
        --dx: ${dx}px;
        --dy: ${dy}px;
        width: ${size}px;
        height: ${size}px;
        left: ${55 + Math.random() * 40}%;
        top: ${40 + Math.random() * 50}%;
        transform: rotate(45deg);
      `;
      container.appendChild(hex);
    }
  })();
