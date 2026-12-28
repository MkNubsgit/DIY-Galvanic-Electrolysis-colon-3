import sys
def deck(stages, rskin, q1='short', lim=True, rb='22k'):
    L = ['* dickson %d stages' % stages,
         '.model SD D(IS=3u N=1.05 RS=0.1 CJO=50p)',
         '.model N3904 NPN(IS=6.7f BF=200 VAF=74 IKF=66m)',
         'VA a 0 PULSE(0 3.3 0 1u 1u 499u 1000u)',
         'VB b 0 PULSE(3.3 0 0 1u 1u 499u 1000u)',
         'VF f 0 3.3',
         'RA1 a pa 260', 'RA2 a pa 260', 'RB1 b pb 260', 'RB2 b pb 260',
         'RF f bin 260']
    prev = 'bin'
    for k in range(1, stages):
        L += ['D%d %s n%d SD' % (k, prev, k), 'C%d n%d %s 10u' % (k, k, 'pa' if k % 2 else 'pb')]
        prev = 'n%d' % k
    L += ['D%d %s hv SD' % (stages, prev), 'CO hv 0 10u',
          'R5 hv ret 2k', 'RSK ret ndl %s' % rskin]
    if lim:
        L += ['Q2 ndl qb qe N3904', 'RB ndl qb %s' % rb, 'RS qe x 390', 'Q3 qb qe x N3904']
    else:
        L += ['RL0 ndl x 0.01']
    L += ['RQ1 x sense 0.5' if q1 == 'short' else 'IQ x sense 1m', 'R12 sense 0 1k',
          '.tran 10u 600m uic', '.control', 'run',
          'meas tran hv avg v(hv) from=500m to=600m',
          'meas tran vs avg v(sense) from=500m to=600m',
          'meas tran drop avg v(ndl,x) from=500m to=600m',
          '.endc', '.end']
    return '\n'.join(L)
s, r, lim, q1 = int(sys.argv[1]), sys.argv[2], sys.argv[3] == '1', sys.argv[4]
print(deck(s, r, q1=q1, lim=lim))
