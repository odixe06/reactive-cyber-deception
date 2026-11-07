"""Lock sample semantics independently of whether a particular capture passes KS."""
import numpy as np

from scripts.audits.audit_ks_sampling_20261027 import before_after, ecdf_d, indexed, selected
from scripts.audits.audit_ks_null_20261027 import permutation_p
from scripts.audits.audit_ks_time_order_20261027 import ipi


def test_ecdf_handles_ties_and_maximum_separation():
    assert ecdf_d(np.array([0,0,1,1]),np.array([0,1,1,1]))==.25
    assert ecdf_d(np.array([0,0,0]),np.array([1,1,1]))==1


def test_500_intervals_need_501_packets_and_no_event_crossing_interval():
    data={"t":np.arange(1002,dtype=float),"ticks":np.arange(1002,dtype=np.int64)*10,
          "c2s":np.ones(1002,bool),"length":np.ones(1002,int)}
    pair,before,after=before_after(data,"c2s_all",501,500,10)
    assert (before,after)==(501,501)
    assert all(np.array_equal(a,np.ones(500)) for a in pair)
    pair,before,after=before_after(data,"c2s_all",500,500,10)
    assert pair is None and before==500 and after==502


def test_direction_and_payload_filters_do_not_silently_drop_acks():
    data={"t":np.arange(4,dtype=float),"ticks":np.arange(4),
          "c2s":np.array([True,True,False,False]),"length":np.array([0,10,0,20])}
    assert selected(data,"c2s_all").tolist()==[0,1]
    assert selected(data,"c2s_payload").tolist()==[1]
    assert selected(data,"both_all").tolist()==[0,1,2,3]
    assert selected(data,"both_payload").tolist()==[1,3]


def test_indexed_pairs_keep_every_complete_window_including_failures():
    a=np.arange(1250);b=np.arange(1100)
    pairs=indexed(a,b,500)
    assert len(pairs)==2
    assert pairs[1][0].tolist()==list(range(500,1000))
    assert len(indexed(a,b,500,250))==3


def test_permutation_uses_absolute_D_upper_tail_and_preserves_whole_blocks():
    # Independent label assignments: only two of C(8,4)=70 attain D=1.
    a,b=np.zeros(4),np.ones(4)
    iid=permutation_p(a,b,1,20261027)
    blocked=permutation_p(a,b,2,20261027)
    assert iid["D"]==blocked["D"]==1
    assert iid["p"]==2/70
    assert blocked["p"]==2/6
    assert iid["enumerated_all_block_assignments"]
    assert permutation_p(a,a,1,20261027)["p"]==1


def test_bidirectional_timestamp_interleaving_keeps_packets_and_ties():
    # Both directions are monotonic separately; merged record order is not.
    ticks=np.array([0,2,1,2,4])
    data={"t":ticks/10,"ticks":ticks,"c2s":np.array([True,True,False,False,True]),
          "length":np.ones(5,int)}
    record=ipi(data,"both_all",0,0,10,False)
    ordered=ipi(data,"both_all",0,0,10,True)
    assert len(record)==len(ordered)==4
    assert record.min()<0 and ordered.tolist()==[.1,.1,0.,.2]
    assert ordered.sum()==.4  # Same timestamp span, zero-length tie retained.
    assert np.array_equal(ipi(data,"c2s_all",0,0,10,False),
                          ipi(data,"c2s_all",0,0,10,True))
