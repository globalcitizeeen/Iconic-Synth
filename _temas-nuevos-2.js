
    // downtempo: half-time drums, long round bass notes, a warm pad and a soft pentatonic lead that floats on vibrato
    { title:'Seda', bpm:88, swing:.1,
      roots:[41,45,38,43], chords:['M','m','m','M'],
      bass:{0:[0,6,1], 6:[7,2], 8:[12,4], 12:[7,4]},
      pad:{every:1, from:0, gain:.026},
      kick:'X.......X.x.....', snare:'........X.......', hat:'x.x.x.x.x.x.x.x.', from:{kick:2, hat:2, snare:4},
      lead:[[4, [[0,81,6],[6,79,2],[8,77,8],[16,76,4],[20,79,4],[24,81,8],[32,77,6],[38,74,2],[40,72,8],[48,74,8],[56,71,8]]],
            [12, [[0,84,6],[6,81,2],[8,79,8],[16,84,4],[20,83,4],[24,81,8],[32,86,6],[38,84,2],[40,81,8],[48,83,6],[54,81,2],[56,79,8]]]],
      v:{bassQ:3, bassBase:160, bassPk:500, accPk:800, glide:.12, vib:10, echo:3, fb:.4, leadPk:2600, leadSus:1500, wave:['triangle','sine','sine']} },

    // minimal melodic techno: a sequence with rests that turns in place, its filter rising and falling every eight bars,
    // and long open notes above it
    { title:'Órbita', bpm:120, swing:0,
      roots:[45,45,41,43], chords:['m','m','M','M'],
      arp:{pat:[0,null,12,7,null,100,12,null,0,null,12,7,null,112,7,null], oct:12},
      open:(bar, i) => .5 - .5*Math.cos(2*Math.PI*(bar*16 + i)/128),
      pad:{every:4, from:8, gain:.02},
      kick:'X...X...X...X...', snare:'....x.......x...', hat:'..x...x...x...x.', from:{kick:2, hat:4, snare:8},
      lead:[[4, [[0,76,16],[16,81,8],[24,79,8],[32,77,12],[44,72,4],[48,74,16]]],
            [8, [[0,84,12],[12,83,4],[16,81,16],[32,84,8],[40,81,8],[48,83,8],[56,86,8]]],
            [12, [[0,88,16],[16,84,8],[24,83,8],[32,89,8],[40,88,8],[48,86,16]]]],
      v:{bassQ:12, bassBase:140, bassPk:1100, accPk:1700, glide:.08, vib:5, echo:3, fb:.5, leadPk:2800, leadSus:1500, bassGain:.34} },

    // two-step garage: a skipping beat, a bass that bounces between root and octave and a short lead in chopped
    // phrases, like a sampled voice
    { title:'Brisa', bpm:132, swing:.22,
      roots:[40,45,43,38], chords:['m','m','M','M'],
      bass:{0:[0,3,1], 3:[12,1], 6:[0,2], 9:[7,1,1], 10:[0,2], 14:[12,2]},
      pad:{every:1, from:4, gain:.022},
      kick:'X.........X.....', snare:'....X.......X...', hat:'.xx..x.x.xx..x.x', from:{kick:0, hat:0, snare:2, bass:2},
      lead:[[4, [[2,79,2],[4,83,4],[10,79,2],[12,78,4],[18,81,2],[20,84,4],[26,81,2],[28,79,4],[34,83,2],[36,86,4],[42,83,2],[44,81,4],[50,81,2],[52,78,6],[60,76,4]]],
            [12, [[0,88,4],[4,86,2],[6,83,6],[12,86,4],[16,88,4],[20,84,4],[24,81,8],[32,86,4],[36,91,4],[40,90,8],[48,90,4],[52,88,4],[56,86,8]]]],
      v:{bassQ:5, bassBase:150, bassPk:700, accPk:1100, glide:.04, vib:4, echo:3, fb:.3, leadPk:3800, leadSus:2000, wave:['sawtooth','triangle','sine']} },

    // bright, open electronica: a major arpeggio in ninths, a steady beat and a lead that rises like the sun coming up
    { title:'Mañana clara', bpm:108, swing:0,
      roots:[38,45,35,43], chords:['M','M','m','M'],
      arp:{pat:[0,7,112,7,14,7,112,7,0,7,112,19,14,null,112,7], oct:12},
      open:(bar, i) => .35 + .25*Math.sin(2*Math.PI*(bar*16 + i)/64),
      pad:{every:1, from:0, gain:.022},
      kick:'X.....X...X.....', snare:'....X.......X...', hat:'x.x.x.x.x.x.x.x.', from:{kick:4, hat:2, snare:4},
      lead:[[4, [[0,78,6],[6,81,2],[8,85,8],[16,85,4],[20,83,4],[24,81,8],[32,83,6],[38,86,2],[40,85,8],[48,83,8],[56,79,8]]],
            [8, [[0,81,8],[8,78,8],[16,76,12],[28,73,4],[32,74,8],[40,78,8],[48,79,16]]],
            [12, [[0,90,8],[8,88,4],[12,86,4],[16,88,8],[24,85,8],[32,86,4],[36,85,4],[40,83,8],[48,86,6],[54,83,2],[56,81,8]]]],
      v:{bassQ:8, bassBase:280, bassPk:1300, accPk:1900, glide:.08, vib:6, echo:3, fb:.45, leadPk:3400, leadSus:1900, bassGain:.3} },
