// The spec calls for separate Home / Research pages, but since the
// landing view and the active-research view are the *same* workspace
// transforming based on state (not separate routes a user navigates
// between), they're implemented as one stateful `Workspace` component.
// This file re-exports it under the requested name for anyone looking
// for pages/Home.tsx specifically.
export { Workspace as Home } from "./Workspace";
export { Workspace as Research } from "./Workspace";
