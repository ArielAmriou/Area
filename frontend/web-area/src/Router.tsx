import { BrowserRouter, Routes, Route } from "react-router";
import App from "./Pages/status/App";
import Home from "./Pages/home/Home";
import Login from "./Pages/auth/Login";
import Register from "./Pages/auth/Register";
import Services from "./Pages/services/Services";

const routes: { [route: string] : React.JSX.Element; } = {
    "/": <Home/>,
    "/status": <App/>,
    "/login": <Login/>,
    "/register": <Register/>,
    "/services": <Services/>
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