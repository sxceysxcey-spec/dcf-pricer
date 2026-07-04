import { useEffect, useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import type { SensitivityResult } from "../lib/api";

const PLANE_SIZE = 10;
const HEIGHT_SCALE = 6;

function clamp01(n: number): number {
  return Math.min(1, Math.max(0, n));
}

function normalize(value: number, min: number, max: number): number {
  if (max === min) return 0.5;
  return clamp01((value - min) / (max - min));
}

/** Forward/backward-fill null cells (economically invalid wacc/terminal_growth combos) with the nearest valid price in the same row, so the mesh has no holes. */
function fillNulls(prices: (number | null)[][]): number[][] {
  let fallback = 0;
  outer: for (const row of prices) {
    for (const v of row) {
      if (v !== null) {
        fallback = v;
        break outer;
      }
    }
  }

  return prices.map((row) => {
    const filled = [...row];
    for (let j = 0; j < filled.length; j++) {
      if (filled[j] === null) {
        let left: number | null = null;
        for (let k = j - 1; k >= 0; k--) {
          if (filled[k] !== null) {
            left = filled[k];
            break;
          }
        }
        let right: number | null = null;
        for (let k = j + 1; k < filled.length; k++) {
          if (filled[k] !== null) {
            right = filled[k];
            break;
          }
        }
        filled[j] = left ?? right ?? fallback;
      }
    }
    return filled as number[];
  });
}

/** Red (overvalued, DCF < market) through gray through green (undervalued, DCF > market), clamped at +/-60% relative difference. */
function priceColor(price: number, currentPrice: number): THREE.Color {
  const relative = currentPrice === 0 ? 0 : (price - currentPrice) / currentPrice;
  const t = clamp01((relative + 0.6) / 1.2);
  const overvalued = new THREE.Color("#e0455f");
  const neutral = new THREE.Color("#8b8fa3");
  const undervalued = new THREE.Color("#3ddc84");
  const color = new THREE.Color();
  if (t < 0.5) {
    color.lerpColors(overvalued, neutral, t / 0.5);
  } else {
    color.lerpColors(neutral, undervalued, (t - 0.5) / 0.5);
  }
  return color;
}

interface BuiltSurface {
  geometry: THREE.BufferGeometry;
  minGrowth: number;
  maxGrowth: number;
  minWacc: number;
  maxWacc: number;
  minPrice: number;
  maxPrice: number;
}

function buildSurface(sensitivity: SensitivityResult): BuiltSurface {
  const { growth_values: gVals, wacc_values: wVals, prices, current_price } = sensitivity;
  const filled = fillNulls(prices);
  const rows = gVals.length;
  const cols = wVals.length;

  const flat = filled.flat();
  let minPrice = Math.min(...flat, current_price);
  let maxPrice = Math.max(...flat, current_price);
  if (minPrice === maxPrice) {
    minPrice -= 1;
    maxPrice += 1;
  }

  const minGrowth = gVals[0];
  const maxGrowth = gVals[gVals.length - 1];
  const minWacc = wVals[0];
  const maxWacc = wVals[wVals.length - 1];

  const positions = new Float32Array(rows * cols * 3);
  const colors = new Float32Array(rows * cols * 3);

  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < cols; j++) {
      const idx = i * cols + j;
      const x = normalize(gVals[i], minGrowth, maxGrowth) * PLANE_SIZE - PLANE_SIZE / 2;
      const z = normalize(wVals[j], minWacc, maxWacc) * PLANE_SIZE - PLANE_SIZE / 2;
      const y = normalize(filled[i][j], minPrice, maxPrice) * HEIGHT_SCALE;
      positions[idx * 3] = x;
      positions[idx * 3 + 1] = y;
      positions[idx * 3 + 2] = z;

      const color = priceColor(filled[i][j], current_price);
      colors[idx * 3] = color.r;
      colors[idx * 3 + 1] = color.g;
      colors[idx * 3 + 2] = color.b;
    }
  }

  const indices: number[] = [];
  for (let i = 0; i < rows - 1; i++) {
    for (let j = 0; j < cols - 1; j++) {
      const a = i * cols + j;
      const b = i * cols + (j + 1);
      const c = (i + 1) * cols + j;
      const d = (i + 1) * cols + (j + 1);
      indices.push(a, c, b, b, c, d);
    }
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();

  return { geometry, minGrowth, maxGrowth, minWacc, maxWacc, minPrice, maxPrice };
}

interface MarkerProps {
  built: BuiltSurface;
  growth: number;
  wacc: number;
  price: number;
  color: string;
  reducedMotion: boolean;
}

/** A marker that glides toward its target position each frame rather than snapping, so slider changes feel continuous. Snaps instantly under prefers-reduced-motion. */
function GlidingMarker({ built, growth, wacc, price, color, reducedMotion }: MarkerProps) {
  const ref = useRef<THREE.Mesh>(null);
  const target = useMemo(() => new THREE.Vector3(), []);

  useFrame(() => {
    if (!ref.current) return;
    const x = normalize(growth, built.minGrowth, built.maxGrowth) * PLANE_SIZE - PLANE_SIZE / 2;
    const z = normalize(wacc, built.minWacc, built.maxWacc) * PLANE_SIZE - PLANE_SIZE / 2;
    const y = normalize(price, built.minPrice, built.maxPrice) * HEIGHT_SCALE;
    target.set(x, y, z);

    if (reducedMotion) {
      ref.current.position.copy(target);
    } else {
      ref.current.position.lerp(target, 0.15);
    }
  });

  return (
    <mesh ref={ref}>
      <sphereGeometry args={[0.18, 16, 16]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.7} />
    </mesh>
  );
}

function MarketPricePlane({ built, currentPrice }: { built: BuiltSurface; currentPrice: number }) {
  const y = normalize(currentPrice, built.minPrice, built.maxPrice) * HEIGHT_SCALE;
  return (
    <mesh position={[0, y, 0]} rotation={[-Math.PI / 2, 0, 0]}>
      <planeGeometry args={[PLANE_SIZE, PLANE_SIZE]} />
      <meshBasicMaterial color="#e2e8f0" transparent opacity={0.12} side={THREE.DoubleSide} depthWrite={false} />
    </mesh>
  );
}

interface DCFSurfaceProps {
  sensitivity: SensitivityResult | null;
  sliderGrowth: number;
  sliderWacc: number;
  /** Latest known single-point implied price (from /api/dcf), used as the marker's target height. */
  liveImpliedPrice: number | null;
  reducedMotion: boolean;
}

export function DCFSurface({
  sensitivity,
  sliderGrowth,
  sliderWacc,
  liveImpliedPrice,
  reducedMotion,
}: DCFSurfaceProps) {
  const built = useMemo(() => (sensitivity ? buildSurface(sensitivity) : null), [sensitivity]);

  useEffect(() => {
    return () => {
      built?.geometry.dispose();
    };
  }, [built]);

  if (!sensitivity || !built) {
    return (
      <div className="surface-wrapper">
        <div className="surface-placeholder">Loading sensitivity surface…</div>
      </div>
    );
  }

  return (
    <div className="surface-wrapper">
      <Canvas camera={{ position: [8, 7, 8], fov: 45 }}>
        <ambientLight intensity={0.7} />
        <directionalLight position={[5, 10, 5]} intensity={0.8} />

        <mesh geometry={built.geometry}>
          <meshStandardMaterial vertexColors roughness={0.55} metalness={0.05} side={THREE.DoubleSide} />
        </mesh>
        <mesh geometry={built.geometry}>
          <meshBasicMaterial wireframe color="#000000" transparent opacity={0.08} />
        </mesh>

        <MarketPricePlane built={built} currentPrice={sensitivity.current_price} />

        <GlidingMarker
          built={built}
          growth={sliderGrowth}
          wacc={sliderWacc}
          price={liveImpliedPrice ?? sensitivity.base_point.price}
          color="#fbbf24"
          reducedMotion={reducedMotion}
        />

        <OrbitControls
          enableDamping={!reducedMotion}
          dampingFactor={0.12}
          minDistance={5}
          maxDistance={22}
        />
      </Canvas>

      <div className="surface-legend">
        <span className="legend-item">
          <span className="legend-swatch undervalued" /> DCF above market price
        </span>
        <span className="legend-item">
          <span className="legend-swatch overvalued" /> DCF below market price
        </span>
        <span className="legend-item">
          <span className="legend-swatch marker" /> Your current growth / WACC
        </span>
        <span className="legend-item">
          <span className="legend-swatch plane" /> Current market price plane
        </span>
      </div>
    </div>
  );
}
