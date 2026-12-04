// Point d'entrée unique : tout est regroupé dans un seul fichier local (aucun CDN).
import * as THREE from 'three';
import ForceGraph3D from '3d-force-graph';
import ForceGraph from 'force-graph';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

window.CerveauLibs = { THREE, ForceGraph3D, ForceGraph, UnrealBloomPass, OutputPass, marked, DOMPurify };
