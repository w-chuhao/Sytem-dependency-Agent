# Graph Data Layer


The graph is the product's core map. It should represent both logical and
runtime relationships.

Current logical examples:

- `System A AFFECTS System B`
- protocol-specific dependencies
- propagation behavior
- possible root causes

Future runtime examples:

- `Deployment owns Pod`
- `Service selects Pod`
- `Ingress exposes Service`
- `Pod uses ConfigMap`
- `Pod references SecretMetadata`
- `Incident affects Service`
- `Alert triggeredBy MetricSeries`
- `LogStream belongsTo Pod`

Every runtime object should connect back to a stable service or system ID when
possible.
