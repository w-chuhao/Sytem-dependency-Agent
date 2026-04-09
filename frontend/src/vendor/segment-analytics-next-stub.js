const noop = () => undefined;
const resolved = Promise.resolve({});

class NoopAnalyticsInstance {
  track = noop;
  page = noop;
  identify = noop;
  group = noop;
  alias = noop;
  screen = noop;
  reset = noop;
  user = () => ({ anonymousId: noop, id: noop, traits: () => ({}) });
  ready = callback => {
    if (typeof callback === "function") callback();
  };
}

export class Analytics extends NoopAnalyticsInstance {}

export const AnalyticsBrowser = {
  load: () => ({
    then: callback => (typeof callback === "function" ? Promise.resolve(callback(new NoopAnalyticsInstance())) : resolved),
    catch: () => resolved,
    finally: callback => {
      if (typeof callback === "function") callback();
      return resolved;
    }
  }),
  standalone: () => new NoopAnalyticsInstance()
};

export const getGlobalAnalytics = () => undefined;
export const segmentio = {};
export const resolveAliasArguments = (...args) => args;
export const resolveArguments = (...args) => args;
export const resolvePageArguments = (...args) => args;
export const resolveUserArguments = (...args) => args;
export const UniversalStorage = class {};
export const Store = class {};
export const StorageObject = class {};

export default {
  Analytics,
  AnalyticsBrowser,
  getGlobalAnalytics,
  segmentio,
  resolveAliasArguments,
  resolveArguments,
  resolvePageArguments,
  resolveUserArguments,
  UniversalStorage,
  Store,
  StorageObject
};
