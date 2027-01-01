"use strict";
const summarize=r=>{let out={};for(let kind of [...r.all,"all"]){let b=r.raw.filter(x=>kind==="all"?r.all.indexOf(x[0])<6:x[0]===kind);const sum=f=>b.reduce((v,x)=>v+f(x),0);const pct=(x,y)=>+(100*(1-x/y)).toFixed(3);out[kind]=r.modes.map((m,i)=>{let c=sum(x=>x[4][i][0]);return [m,pct(c,sum(x=>x[4][0][0])),pct(c,sum(x=>x[2])),pct(c,sum(x=>x[3])),sum(x=>x[4][i][1]),sum(x=>+(x[4][i][0]<x[4][0][0])),+c.toFixed(3)]})}return out};
const Z005=summarize(require("./zero-z005.json"));
const Z006=summarize(require("./zero-z006.json"));
delete Z006.all;
console.log(JSON.stringify({Z005,Z006},null,2));
