// One Courtyard43-only calibration. Lighting uses linear values; grading runs
// once after ACES and sRGB encoding. No shared Yongwang constants are changed.
export const COURTYARD_LOOK=Object.freeze({
  version:'north44',exposure:1.15,
  // Keep snow brightness at the north opening instead of stacking uniform
  // IBL, hemisphere and room-centre fill over every surface equally.
  // Closed-curtain visibility and the single switched lamp remain separate.
  environmentBase:.115,environmentGain:.11,
  skyBase:.16,skyGain:.174,skyColor:'#f0f3f6',
  groundClosedColor:'#776756',groundOpenColor:'#a49a8d',
  daylightBase:.025,daylightGain:1.18,daylightShadow:.74,daylightColor:'#f3f2eb',
  windowBase:.035,windowGain:1.24,
  bounceBase:.105,bounceGain:.21,bounceColor:'#ffd8aa',
  diffuseGain:1.12,floorReflection:.123,
  saturation:.965,contrast:1.055,
  // Warm middle values, restrained cool shadows and neutral snow highlights.
  warmth:[.012,.005,-.004],shadowLift:[0,0,0],
  highlightReduction:0,vignette:.006,
});
