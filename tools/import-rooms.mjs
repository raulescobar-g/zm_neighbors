// Optional refresh from a furnished Rooms checkout with dependencies installed.
// The generated data is checked in. No monorepo dependency at build time.
import { readFileSync, writeFileSync } from "node:fs";
import { resolve, join } from "node:path";
import { pathToFileURL } from "node:url";
if (!process.argv[2]) throw new Error("Usage: node tools/import-rooms.mjs /path/to/rooms");
const app = resolve(process.argv[2], "app");
const src = (name) => import(pathToFileURL(join(app, "domain/apartment", name + ".ts")));
const { buildModel } = await src("model");
const { default: spec } = await src("sylvan-a3");
const { neighbor, corner, path, fixtures } = await src("neighborhood");
const { furnishing, chaise } = await src("royce-furniture");
const collision = JSON.parse(readFileSync(join(app, "render/walk/walk-collision.json"), "utf8"));
// Only geometry crosses the boundary. Omit real listings, addresses, purchase
// choices, item notes, personal references, embedded URLs and any unknown fields.
function shell({ceiling, rooms, walls}) {
  return {
    ceiling,
    rooms: rooms.map(({id, floor, pts, outdoor}) => ({id, floor, pts, outdoor})),
    walls: walls.map(({id, kind, a, b, T, h, ext0, ext1, pos, neg, openings}) => ({
      id, kind, a, b, T, h, ext0, ext1, pos, neg,
      openings: openings.map(({type,t0,t1,sill,top,style})=>({type,t0,t1,sill,top,style})),
    })),
  };
}
const objects = Object.fromEntries(Object.entries(furnishing).map(([key,{x,y,rot,w,d,h}])=>[key,{x,y,rot,w,d,h}]));
const unit_1a = {
  ...shell(buildModel(spec)),
  fixtures: collision.fixtures.map(({h,elev,polys})=>({h,elev,polys})),
  pieces: collision.pieces.map(({x,y,rot,elev,body:{h,polys}},id)=>({id,x,y,rot,elev,h,polys})),
};
const unit_2b = { ...shell(neighbor), pieces: objects, chaise, fixtures };
const out = {unit:"inch", corner, path, unit_1a, unit_2b};
const round = (_,v)=> typeof v === "number" ? Math.round(v*1000)/1000 : v;
writeFileSync(new URL("../data/apartments.json",import.meta.url), JSON.stringify(out,round,2)+"\n");
