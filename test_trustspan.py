import unittest
import copy
import trustspan as t

class TrustSpanTests(unittest.TestCase):
    def test_prior_and_channels(self):
        self.assertAlmostEqual(sum(t.PRIOR),1.0)
        self.assertAlmostEqual(t.vulnerability(t.PRIOR),0.5)
        for domain in t.DOMAINS:
            for q in (None,0.6,0.9,1.0):
                ch=t.channel(domain,q)
                for i in range(4):
                    self.assertAlmostEqual(sum(v[i] for v in ch.values()),1.0)

    def test_correlations_and_refusal(self):
        for domain in t.DOMAINS:
            self.assertEqual(list(t.outcomes(t.PRIOR,domain,None)),
                             [(t.DENIED,1.0,t.PRIOR)])
        # Given S=0, the shared latent context induces positive association.
        pz=[.75,.25]
        a=t.P_ONE['health'][:2];b=t.P_ONE['environment'][:2]
        expected_ab=sum(z*x*y for z,x,y in zip(pz,a,b))
        self.assertGreater(expected_ab,sum(z*x for z,x in zip(pz,a))*sum(z*y for z,y in zip(pz,b)))

    def test_metrics_and_threshold(self):
        for p in t.POLICIES:
            rows=t.benchmark(p,9,0.8)
            prev=0
            for r in rows:
                self.assertGreaterEqual(r['cumulative_leakage']+1e-9,prev)
                self.assertLessEqual(r['utility'],1+1e-9)
                self.assertGreaterEqual(r['utility'],0)
                prev=r['cumulative_leakage']
                if p in ('adaptive','refusal_aware'):
                    self.assertLessEqual(r['worst_posterior'],0.8+1e-9)
                    self.assertAlmostEqual(r['threshold_breach_probability'],0)
        self.assertAlmostEqual(t.benchmark('unrestricted',9)[-1]['utility'],1)
        self.assertAlmostEqual(t.benchmark('fixed',9)[-1]['utility'],2/3)

    def test_frame(self):
        demo=t.frame_demo()
        self.assertTrue(demo['original_valid'])
        self.assertTrue(demo['alteration_detected'])
        self.assertTrue(demo['rehashed_alteration_detected'])
        self.assertTrue(demo['truncation_detected'])
        bad=copy.deepcopy(demo['records'])
        bad[0]['previous_hash']='1'*64
        self.assertFalse(t.verify_records(bad,demo['checkpoint']))

    def test_reproducibility(self):
        self.assertEqual(t.run(),t.run())

if __name__=='__main__':
    unittest.main()
