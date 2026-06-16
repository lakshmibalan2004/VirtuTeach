// js/avatar.js

import * as THREE from 'https://unpkg.com/three@0.158.0/build/three.module.js';
import { GLTFLoader } from 'https://unpkg.com/three@0.158.0/examples/jsm/loaders/GLTFLoader.js';

let scene, camera, renderer;
let avatarModel; 

function init() {
    // 1. Get the container element
    const container = document.getElementById('avatar-container');
    if (!container) {
        console.error("Avatar container not found!");
        return;
    }

    // 2. Scene setup
    scene = new THREE.Scene();
    // Use a slightly different background color for the 3D scene than the page body
    scene.background = new THREE.Color(0x1e242c);

    // 3. Camera setup
    // PerspectiveCamera( fov, aspect, near, far )
    camera = new THREE.PerspectiveCamera(
        75, // Field of view
        container.clientWidth / container.clientHeight, // Aspect ratio
        0.1, // Near clipping plane
        1000 // Far clipping plane
    );
    camera.position.set(0, 1.5, 2.5); // Position camera: x, y (height), z (distance)
    camera.lookAt(0, 1.2, 0); // Make camera look slightly below center to focus on avatar's upper body

    // 4. Renderer setup
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    // Adjust pixel ratio for high-DPI screens (e.g., Retina)
    renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(renderer.domElement);

    // 5. Lighting setup
    // Ambient Light: A soft light that illuminates all objects equally from all directions.
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7); 
    scene.add(ambientLight);

    // Directional Light: Simulates light from a distant source (like the sun). Creates shadows.
    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.9); // white light, strong intensity
    directionalLight.position.set(1, 2, 3).normalize(); // Position it and normalize its direction vector
    scene.add(directionalLight);

    // Another subtle light from the back/side for rim lighting
    const backLight = new THREE.DirectionalLight(0xffffff, 0.3);
    backLight.position.set(-1, 0.5, -2).normalize();
    scene.add(backLight);

    // Load the GLB model
    const loader = new GLTFLoader();

    // Determine which avatar to load based on selected tutor
    const selectedTutor = localStorage.getItem("selectedTutor");
    let avatarPath = 'assets/avatars/luna.glb'; // Default to Luna
    if (selectedTutor === 'Leo') {
        avatarPath = 'assets/avatars/leo.glb';
    }


    loader.load(
        avatarPath, // Dynamic path to the GLB file
        function (gltf) {
            avatarModel = gltf.scene;
            // Scale and position the avatar to fit the scene
            avatarModel.scale.set(1.5, 1.5, 1.5); // Adjust scale as needed
            avatarModel.position.set(0, -1.2, 0); // Adjust Y to sit on the 'ground'

            // Traverse the model to ensure all parts are visible and correctly rendered
            avatarModel.traverse((node) => {
                if (node.isMesh) {
                    node.castShadow = true;
                    node.receiveShadow = true;
                }
            });

            scene.add(avatarModel);
            console.log('Avatar loaded successfully!', avatarModel);
        },
        // Optional: Progress callback
        function (xhr) {
            console.log((xhr.loaded / xhr.total * 100) + '% loaded');
        },
        // Optional: Error callback
        function (error) {
            console.error('An error occurred while loading the avatar:', error);
        }
    );

    // Animation loop (renders the scene repeatedly)
    function animate() {
        requestAnimationFrame(animate);
        // You can add animations/rotations here later
        renderer.render(scene, camera);
    }
    animate(); // Start the animation loop

    // Handle window resizing to make the avatar container responsive
    window.addEventListener('resize', onWindowResize, false);
    function onWindowResize() {
        if (container) {
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
            renderer.setPixelRatio(window.devicePixelRatio); // Re-adjust pixel ratio on resize
        }
    }
}

// Ensure init() is called once the DOM is fully loaded
document.addEventListener('DOMContentLoaded', init);