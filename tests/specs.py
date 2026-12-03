"""Resolved specs equivalent to the r2/r3 builds (regression references). The presets resolve to these except that they
roll the svep (sweep.forming = rolled); r2/r3 marked both, which the regression keeps."""

MAT_PL1600 = {'01': 'Hardox 450', '02': 'S355J2+N', '03': 'Hardox 450', '05': 'S355J2+N', '06': 'Hardox 450', '07': 'Hardox 500',
              '08': 'S355J2+N', '09': 'S355J2+N', '10': 'S355J2+N'}


def pl1600(width=1600.0, keps_method='rule', tag='PL1600', rev='r1'):
    return dict(family='pl', template='PL1600', tag=tag, rev=rev, title='utan rör + S60',
                width_def='cutting', width=width, ledge=10.0, plan_deg=10.5, lean_deg=3.0,
                thickness=dict(svep=10.0, sida=8.0, slit=20.0, tak=10.0, takf=10.0, skar=25.0), skar_w=250.0,
                materials=dict(MAT_PL1600),
                bend=dict(roof=dict(ri=16.0, k=0.33, punch='R10', die='V160'), halfmoon=dict(ri=25.0, k=0.45, punch='R25', die='V160')),
                wear_ribs=dict(enabled=False), det5_deg=42.0, sweep=dict(n_bends=12, forming='either', punch='R10', die='V160', roll_notches=True, notch_step_deg=5.0, valsmall=True),
                side=dict(construction='bent_halfmoon'),
                coupler=dict(type='S60_V2', pin_cc=480.0),
                keps=dict(enabled=True, method=keps_method, len_clearance=8.0, slot_clear=2.0, slot_min_depth=72.4132795759,
                          bend=dict(ri=13.5, k=0.385, punch='R10', die='V80')),
                checks=dict(clash_max_cm3=0.21, hole_cc={'08': 480.0}),
                accepted=dict(r_t_below_ssab=['03 Sida med bockad halvmåne'], near_press_limit=['09 Keps'],
                              short_ends={'03 Sida med bockad halvmåne': 'V160', '09 Keps': 'V80'}), welds=dict(mode='guide'))


def pl1800(clear_tips=1800.0, ear_inside=452.0, keps_method='rule', tag='PL1800_S70', rev='r1'):
    mat = dict(MAT_PL1600)
    return dict(family='pl', template='PL1800', tag=tag, rev=rev, title='utan rör + S70',
                width_def='clear_tips', width=clear_tips, ledge=10.0, plan_deg=10.4, lean_deg=2.1,
                thickness=dict(svep=10.0, sida=10.0, slit=20.0, tak=12.0, takf=12.0, skar=30.0), skar_w=300.0,
                materials=mat,
                bend=dict(roof=dict(ri=16.0, k=0.33, punch='R10', die='V160'), halfmoon=dict(ri=25.0, k=None, punch='R25', die='V160')),
                wear_ribs=dict(enabled=False), det5_deg=30.0, sweep=dict(n_bends=14, forming='either', punch='R10', die='V160', roll_notches=True, notch_step_deg=5.0, valsmall=True),
                side=dict(construction='bent_halfmoon'),
                coupler=dict(type='S70_P1800', ear_inside=ear_inside, ear_t=30.0),
                keps=dict(enabled=True, method=keps_method, len_clearance=8.0, slot_clear=2.0, slot_min_depth=72.4132795759,
                          bend=dict(ri=13.5, k=0.385, punch='R10', die='V80')),
                checks=dict(clash_max_cm3=0.10, hole_cc={'08': 600.0}),
                accepted=dict(r_t_below_ssab=['03 Sida med bockad halvmåne'], near_press_limit=['09 Keps'],
                              short_ends={'03 Sida med bockad halvmåne': 'V160', '09 Keps': 'V80'}), welds=dict(mode='guide'))
