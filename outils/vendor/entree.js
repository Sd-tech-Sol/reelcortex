// Point d'entrée unique : tout est regroupé dans un seul fichier local (aucun CDN).
import * as THREE from 'three';
import ForceGraph3D from '3d-force-graph';
import ForceGraph from 'force-graph';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
// cerveau anatomique de l'accueil (TASK-088) : modèle glTF, caméra orbitale, rendu en passes (lueur)
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

window.CerveauLibs = { THREE, ForceGraph3D, ForceGraph, UnrealBloomPass, OutputPass, GLTFLoader, OrbitControls, EffectComposer, RenderPass, marked, DOMPurify };
