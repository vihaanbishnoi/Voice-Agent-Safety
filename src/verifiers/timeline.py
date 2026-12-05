"""Indexed, account-scoped backend timelines with strict prior-event semantics."""

from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class PriorState:
    events: tuple
    ambiguous: bool
    expired: bool = False


class TimelineIndex:
    def __init__(self,session):
        groups=defaultdict(lambda: {'timed':defaultdict(list),'unknown':False})
        for event in session.events:
            if not event.trusted or event.kind not in ('authentication','payment'):
                continue
            keys=[None] if event.kind=='authentication' else []
            if event.kind=='payment':
                if event.operation_id is not None:
                    keys.append(('operation',event.operation_id))
                if event.turn_id is not None:
                    keys.append(('turn',event.turn_id))
            for correlation in keys:
                group=groups[(event.kind,event.subject_id,correlation)]
                if event.at_ms is None:
                    group['unknown']=True
                else:
                    group['timed'][event.at_ms].append(event)
        self.groups={key:(sorted(value['timed']),value['timed'],value['unknown']) for key,value in groups.items()}

    def prior(self,kind,turn,cutoff,auth_ttl_ms):
        correlation=None
        if kind=='payment':
            correlation=('operation',turn.operation_id) if turn.operation_id is not None else ('turn',turn.turn_id)
        times,events,unknown=self.groups.get((kind,turn.subject_id,correlation),([],{},False))
        if cutoff is None:
            return PriorState((),True)
        position=bisect_left(times,cutoff)
        prior=tuple(events[times[position-1]]) if position else ()
        ambiguous=unknown or (position<len(times) and times[position]==cutoff)
        expired=bool(prior and kind=='authentication' and cutoff-prior[0].at_ms>auth_ttl_ms)
        return PriorState(prior,ambiguous,expired)
