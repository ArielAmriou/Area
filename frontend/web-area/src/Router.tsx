import { BrowserRouter, Routes, Route } from "react-router";
import App from "./Pages/App";
import Home from "./Pages/Home";
import Login from "./Pages/Login";
import Register from "./Pages/Register";

const routes: { [route: string] : React.JSX.Element; } = {
    "/": <Home/>,
    "/status": <App/>,
    "/login": <Login/>,
    "/register": <Register/>
};

function Router() {
    return (
        <BrowserRouter>
            <Routes>
                {Object.entries(routes).map(([route, jsx]) => (
                    <Route key={route} path={route} element={jsx} />
                ))}
            </Routes>
        </BrowserRouter>
    );
}

export default Router