
    // deep house: a soft four-on-the-floor, open hats on the off-beat, a warm pad on every bar and a lead that
    // says little and says it well, in a slow echo
    { title:'Terciopelo', bpm:122, swing:.06,
      roots:[45,41,48,43], chords:['m','M','M','M'],
      bass:{0:[0,2,1], 3:[0,1], 6:[12,1], 7:[0,1], 10:[0,2,1], 13:[7,1], 14:[12,2]},
      open:(bar, i) => .3 + .2*Math.sin(2*Math.PI*(bar*16 + i)/128),
      pad:{every:1, from:0, gain:.026},
      kick:'x...x...x...x...', snare:'....x.......x...', hat:'..X...X...X...X.', from:{kick:0, hat:2, snare:4, bass:2},
      lead:[[4, [[0,76,6],[6,81,2],[8,84,8],[16,84,6],[22,81,2],[24,77,8],[32,79,6],[38,76,2],[40,79,6],[46,84,2],[48,83,8],[56,79,8]]],
            [12, [[0,88,6],[6,84,2],[8,81,8],[16,89,6],[22,88,2],[24,84,8],[32,88,6],[38,91,2],[40,88,6],[46,84,2],[48,86,8],[56,83,8]]]],
      v:{bassQ:6, bassBase:160, bassPk:700, accPk:1100, glide:.06, vib:5, echo:3, fb:.42, leadPk:3000, leadSus:1500, bassGain:.42, wave:['triangle','sawtooth','sine']} },

    // glassy arpeggio with rests, in ninths, a filter that breathes over the whole song, a pad and long pure notes
    { title:'Cristal', bpm:96, swing:0,
      roots:[38,38,35,35,43,43,45,45], chords:['M','M','m','m','M','M','M','M'],
      arp:{pat:[0,7,112,14,null,19,112,7,0,7,112,14,19,null,14,7], oct:12},
      open:(bar, i) => .5 - .5*Math.cos(2*Math.PI*(bar*16 + i)/256),
      pad:{every:2, from:0, gain:.03},
      kick:'x.......x.......', snare:'................', hat:'....x.......x...', from:{kick:8, hat:4, snare:99},
      lead:[[4, [[0,81,12],[12,78,4],[16,83,16],[32,86,12],[44,85,4],[48,81,16]]],
            [8, [[0,78,12],[12,76,4],[16,74,16],[32,78,8],[40,81,8],[48,83,16]]],
            [12, [[0,86,8],[8,83,8],[16,90,12],[28,88,4],[32,88,16],[48,85,16]]]],
      v:{bassQ:9, bassBase:300, bassPk:1400, accPk:2000, glide:.12, vib:5, echo:3, fb:.5, leadPk:2400, leadSus:1400, bassGain:.3, wave:['sine','triangle','sine']} },

    // neo-soul after midnight: a lazy swing, a round bass that walks, soft keys and a lead that sings in sevenths
    { title:'Medianoche', bpm:84, swing:.16,
      roots:[38,43,36,45], chords:['m','M','M','m'],
      bass:{0:[0,3,1], 4:[7,1], 6:[12,2], 10:[0,1], 11:[10,1], 12:[7,3]},
      pad:{every:1, from:0, gain:.024},
      kick:'X......x..X.....', snare:'....X.......X..x', hat:'x.x.x.x.x.x.x.x.', from:{kick:2, hat:2, snare:2},
      lead:[[4, [[0,77,4],[4,81,4],[8,84,8],[16,83,6],[22,81,2],[24,79,8],[32,76,6],[38,79,2],[40,84,8],[48,81,12],[60,79,4]]],
            [12, [[0,86,6],[6,84,2],[8,81,8],[16,83,4],[20,86,4],[24,89,8],[32,88,8],[40,86,4],[44,84,4],[48,84,8],[56,81,8]]]],
      v:{bassQ:3, bassBase:170, bassPk:550, accPk:850, glide:.1, vib:9, echo:3, fb:.3, leadPk:3200, leadSus:1800, wave:['sine','sine','triangle']} },

    // melodic house that climbs: a rolling off-beat bass whose filter opens bar by bar, the drums arriving one by one
    // and a lead that becomes an anthem in the last four bars
    { title:'Ascenso', bpm:124, swing:0,
      roots:[41,43,45,36], chords:['M','M','m','M'],
      arp:{pat:[null,0,12,0,null,0,12,7,null,0,12,0,null,0,112,7], oct:0},
      open:(bar, i) => .05 + .8*Math.min(1, (bar*16 + i)/224),
      pad:{every:2, from:4, gain:.022},
      kick:'X...X...X...X...', snare:'....x.......x...', hat:'..X...X...X...X.', from:{kick:4, hat:2, snare:8},
      lead:[[4, [[0,72,16],[16,74,16],[32,76,16],[48,79,16]]],
            [8, [[0,84,4],[4,81,4],[8,77,4],[12,81,4],[16,86,8],[24,83,8],[32,88,8],[40,84,8],[48,84,4],[52,86,4],[56,88,8]]],
            [12, [[0,89,4],[4,88,4],[8,84,4],[12,81,4],[16,86,4],[20,88,4],[24,91,8],[32,93,12],[44,91,4],[48,91,8],[56,88,8]]]],
      v:{bassQ:8, bassBase:120, bassPk:900, accPk:1300, glide:.05, vib:6, echo:3, fb:.45, leadPk:4200, leadSus:2200, bassGain:.36} },
