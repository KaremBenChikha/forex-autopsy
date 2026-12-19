"""Experiment definitions. VARIANTS: id -> (family, fn, params). Run: python src/exp.py design [ids...]"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from run import *
G5 = ['SPY', 'EFA', 'IEF', 'VNQ', 'DBC']
G9 = ['SPY', 'IWM', 'EFA', 'EEM', 'IEF', 'TLT', 'GLD', 'DBC', 'VNQ']
SECT = 'XLB XLE XLF XLI XLK XLP XLU XLV XLY'.split()
RP7 = ['SPY', 'EFA', 'IEF', 'TLT', 'GLD', 'DBC', 'VNQ']
V = {}
# F1 trend
V['T1_g5_sma10'] = ('1 trend', S.trend, dict(univ=G5, sma=10))
V['T1_g5_sma7'] = ('1 trend', S.trend, dict(univ=G5, sma=7))
V['T1_g5_sma13'] = ('1 trend', S.trend, dict(univ=G5, sma=13))
V['T2_g5_d200'] = ('1 trend', S.trend, dict(univ=G5, kind='dsma', days=200))
V['T2_g5_d200_W'] = ('1 trend', S.trend, dict(univ=G5, kind='dsma', days=200, freq='W'))
V['T3_g5_tsmom12'] = ('1 trend', S.trend, dict(univ=G5, kind='tsmom', sma=12))
V['T4_g9_sma10'] = ('1 trend', S.trend, dict(univ=G9, sma=10))
V['T5_g5_sma10_offIEF'] = ('1 trend', S.trend, dict(univ=G5, sma=10, off='IEF'))
V['T6_g5_blend'] = ('1 trend', S.trend, dict(univ=G5, kind='blend', sma=12))
V['T6_g9_blend'] = ('1 trend', S.trend, dict(univ=G9, kind='blend', sma=12))
# F2 momentum
V['M1_gem12'] = ('2 momentum', S.gem, dict(look=12))
V['M1_gem9'] = ('2 momentum', S.gem, dict(look=9))
V['M1_gem6'] = ('2 momentum', S.gem, dict(look=6))
V['M2_adm_spy_scz_tlt'] = ('2 momentum', S.gem, dict(eq=['SPY', 'SCZ'], bond='TLT', accel=True, look=6))
V['M2_adm_spy_efa_tlt'] = ('2 momentum', S.gem, dict(eq=['SPY', 'EFA'], bond='TLT', accel=True, look=6))
V['M3_sect_top3_m6'] = ('2 momentum', S.relmom, dict(univ=SECT, top=3, score='m6'))
V['M3_sect_top3_m6_trend'] = ('2 momentum', S.relmom, dict(univ=SECT, top=3, score='m6', spy_trend=True))
V['M3_sect_top3_121'] = ('2 momentum', S.relmom, dict(univ=SECT, top=3, score='12-1'))
V['M4_g9_top3_13612_abs'] = ('2 momentum', S.relmom, dict(univ=G9, top=3, score='13612', abs=True))
V['M4_g9_top3_m6_abs'] = ('2 momentum', S.relmom, dict(univ=G9, top=3, score='m6', abs=True))
# F3 vol target / risk parity
V['V1_spy_tv12'] = ('3 voltarget', S.voltarget, dict(tv=0.12))
V['V1_spy_tv15'] = ('3 voltarget', S.voltarget, dict(tv=0.15))
V['V2_spy_tv15_cap15'] = ('3 voltarget', S.voltarget, dict(tv=0.15, cap=1.5))
V['V3_spy_tv12_W'] = ('3 voltarget', S.voltarget, dict(tv=0.12, freq='W'))
V['R1_rp7'] = ('3 riskparity', S.riskparity, dict(univ=RP7))
V['R2_rp7_tv8_cap15'] = ('3 riskparity', S.riskparity, dict(univ=RP7, tv=0.08, cap=1.5))
V['R3_rp_spy_tlt_gld'] = ('3 riskparity', S.riskparity, dict(univ=['SPY', 'TLT', 'GLD']))
V['R4_rp7_trend'] = ('3 riskparity', S.riskparity, dict(univ=RP7, trend=True))
V['R4_rp7_trend_tv10_cap15'] = ('3 riskparity', S.riskparity, dict(univ=RP7, trend=True, tv=0.10, cap=1.5))
# F4 overlays on SPY
V['O1_spy_sma10'] = ('4 overlay', S.overlay, dict(filt='sma', sma=10))
V['O1_spy_sma7'] = ('4 overlay', S.overlay, dict(filt='sma', sma=7))
V['O1_spy_sma13'] = ('4 overlay', S.overlay, dict(filt='sma', sma=13))
V['O2_spy_d200_D'] = ('4 overlay', S.overlay, dict(filt='dsma', days=200, freq='D'))
V['O2_spy_d200_W'] = ('4 overlay', S.overlay, dict(filt='dsma', days=200, freq='W'))
V['O3_spy_sma10_offIEF'] = ('4 overlay', S.overlay, dict(filt='sma', sma=10, off='IEF'))
V['O4_spy_vol20'] = ('4 overlay', S.overlay, dict(filt='vol', vmax=0.20, freq='W'))
V['O5_spy_credit'] = ('4 overlay', S.overlay, dict(filt='credit', cn=126))
V['O5_spy_credit_or_sma'] = ('4 overlay', S.overlay, dict(filt='credit+sma', cn=126))
V['O6_spy_curve'] = ('4 overlay', S.overlay, dict(filt='curve'))
V['O7_spy_tsmom12'] = ('4 overlay', S.overlay, dict(filt='tsmom', look=12))
V['O7_spy_tsmom12_offIEF'] = ('4 overlay', S.overlay, dict(filt='tsmom', look=12, off='IEF'))
V['O8_spy_sma10_lev15'] = ('4 overlay', S.overlay, dict(filt='sma', sma=10, lev=1.5))
# F5 combos
V['C1_trend_gem_rptrend'] = ('5 combo', S.combo, dict(parts=[(S.trend, dict(univ=G5, sma=10)), (S.gem, dict(look=12)),
                                                              (S.riskparity, dict(univ=RP7, trend=True))]))
V['C2_spy_sma10_tv15'] = ('5 combo', S.voltarget, dict(tv=0.15, trend=True))
V['C3_6040_trend'] = ('5 combo', S.combo, dict(parts=[(S.overlay, dict(filt='sma', sma=10)), (S.overlay, dict(filt='sma', sma=10)),
                                                       (S.overlay, dict(filt='sma', sma=10)), (S.overlay, dict(filt='sma', sma=10, core='IEF')),
                                                       (S.overlay, dict(filt='sma', sma=10, core='IEF'))]))
V['C4_spysma_gem'] = ('5 combo', S.combo, dict(parts=[(S.overlay, dict(filt='sma', sma=10, off='IEF')), (S.gem, dict(look=12))]))
# F6 leveraged ETFs (labelled separate)
V['L1_hfea_55_45_Q'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 0.55, 'TMF': 0.45}, freq='Q'))
V['L2_hfea_d200_cash'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 0.55, 'TMF': 0.45}, freq='D', filt='dsma', eq=['UPRO']))
V['L2_hfea_sma10_M'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 0.55, 'TMF': 0.45}, freq='M', filt='sma', eq=['UPRO']))
V['L3_sso_sma10'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'SSO': 1.0}, freq='M', filt='sma', eq=['SSO']))
V['L3_sso_d200_D'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'SSO': 1.0}, freq='D', filt='dsma', eq=['SSO']))
V['L4_upro_d200_D'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 1.0}, freq='D', filt='dsma', eq=['UPRO']))
V['L4_upro_sma10_M'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 1.0}, freq='M', filt='sma', eq=['UPRO']))
V['L5_upro_bh'] = ('6 LEVERAGED', S.fixedmix, dict(mix={'UPRO': 1.0}, freq='Y'))

if __name__ == '__main__':
    per = sys.argv[1]; ids = sys.argv[2:] or list(V)
    for i in ids:
        fam, fn, p = V[i]
        evaluate(i, fam, fn, p, periods=(per,))
