// Arrows provide height controls; touch has separate held keys.
const movementCodes=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight']);
export function movementKey(event){
  if(event.code==='ArrowUp')return 'MoveUp';
  if(event.code==='ArrowDown')return 'MoveDown';
  return movementCodes.has(event.code)?event.code:null;
}
export function releaseMovementKey(event){
  return movementKey(event);
}
export const touchMovementKeys=Object.freeze({forward:'KeyW',back:'KeyS',left:'KeyA',right:'KeyD',up:'TouchMoveUp',down:'TouchMoveDown'});
export function walkSpeedMultiplier(keys){
  return keys.has('ShiftLeft')||keys.has('ShiftRight')?2:1;
}
export function verticalMovement(keys){
  const up=keys.has('MoveUp')||keys.has(touchMovementKeys.up);
  const down=keys.has('MoveDown')||keys.has(touchMovementKeys.down);
  if(up===down)return 0;
  const keyboard=keys.has(up?'MoveUp':'MoveDown');
  return (up?1:-1)*(keyboard?walkSpeedMultiplier(keys):1);
}
export function wheelHeightDelta(event,pageHeight=800){
  // Some platforms report Shift+wheel on the horizontal axis.
  const delta=event.shiftKey&&event.deltaY===0?event.deltaX:event.deltaY;
  if(event.ctrlKey||!Number.isFinite(delta)||delta===0)return 0;
  const pixels=delta*(event.deltaMode===1?16:event.deltaMode===2?pageHeight:1);
  return -Math.max(-120,Math.min(120,pixels))*.0005*(event.shiftKey?2:1);
}
export function bindWalkWheel({canvas,enabled,move}){
  const onWheel=event=>{
    if(!enabled())return;
    const delta=wheelHeightDelta(event,canvas.clientHeight||800);
    if(!delta)return;
    event.preventDefault();move(delta);
  };
  canvas.addEventListener('wheel',onWheel,{passive:false});
  return ()=>canvas.removeEventListener('wheel',onWheel);
}
